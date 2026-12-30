#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test internal small-Nat results without exposing a lean_object* ABI."""
import argparse
from pathlib import Path

from check_library import compile_one, counts, digest, harness, inventory, rename, require, run, selected, source
from check_pairs import prepare as pairs, validate as validate_pairs
from check_scalar import source as snippet, unit, call

TARGET = "lp_mathlib_Mathlib_Tactic_DepRewrite_instDecidableLECastMode"
HELPER = "lp_mathlib_Mathlib_Tactic_DepRewrite_CastMode_toNat"
RESULT = "lean_object*"
RETURN = "lean_object* v_n_; v_n_ = lean_uint8_to_nat(v_x_); return v_n_;"
BODY = """lean_object* v_a_; lean_object* v_b_; uint8_t v_r_;
v_a_ = l_nat(v_x_);
v_b_ = l_nat(v_y_);
v_r_ = lean_nat_dec_le(v_a_, v_b_);
lean_dec(v_b_);
lean_dec(v_a_);
return v_r_;"""


def function(body=RETURN, name="l_nat", width=8):
    # Change only the return type of each prototype and definition.
    pair = unit(body, (width,), 8, name)
    return tuple(part.replace("LEAN_EXPORT uint8_t ", "LEAN_EXPORT lean_object* ", 1) for part in pair)


def boundaries(work, tool, driver):
    def cases():
        yield [function()], BODY, (8, 8), lambda a, b: a <= b
        yield [function(RETURN.replace("uint8", "uint16"), width=16)], BODY, (16, 16), lambda a, b: a <= b
        yield [function(RETURN.replace("uint8", "uint32"), width=32)], BODY, (32, 32), lambda a, b: a <= b
        nested = "lean_object* v_n_; v_n_ = l_next(v_x_); return v_n_;"
        yield [function(nested), function(RETURN, "l_next")], BODY, (8, 8), lambda a, b: a <= b
        for op, cmp in (("le", lambda a, b: a <= b), ("eq", lambda a, b: a == b),
                        ("lt", lambda a, b: a < b)):
            for n in (0, 127, 4294967295):
                choice = ("if (v_x_ == 0) {" +
                          RETURN.replace("lean_uint8_to_nat(v_x_)", f"lean_unsigned_to_nat({n}u)") +
                          "} else {" + RETURN + "}")
                yield [function(choice)], BODY.replace("dec_le", "dec_" + op), (8, 8), (
                    lambda a, b, n=n, cmp=cmp: cmp(a or n, b or n))

    def negative():
        # Reject a raw object as the public result, even when every arm is small.
        yield snippet(function(name="l_fn"))
        caller = unit(BODY, (8, 8))
        proto, body = function()
        for header in ["uint8_t", "uint32_t", "lean_object", "void*", "lean_object**"]:
            yield snippet(caller, (proto.replace(RESULT, header), body))
            yield snippet(caller, (proto, body.replace(RESULT, header, 1)))
        yield snippet(caller, (proto, ""))
        yield snippet(caller, ("", body))
        yield snippet(caller, (proto, body + body))
        yield snippet(caller, (proto.replace("uint8_t", RESULT), body))
        yield snippet(caller, (proto, body.replace("uint8_t", RESULT)))
        yield snippet(caller, (proto, body.replace("uint8_t", "uint16_t")))
        for op in ("lean_box(v_x_)", "lean_nat_to_uint8(v_x_)", "lean_uint16_to_nat(v_x_)",
                   "lean_uint64_to_nat(v_x_)", "lean_unsigned_to_nat(4294967296u)",
                   "lean_unsigned_to_nat(0)", "lean_unsigned_to_nat(00u)", "lean_unsigned_to_nat(-1u)",
                   "lean_unsigned_to_nat(1ULL)", "l_nat(v_x_)", "l_missing(v_x_)"):
            yield snippet(caller, function(RETURN.replace("lean_uint8_to_nat(v_x_)", op)))
        for text in ("return v_x_;", "lean_object* v_n_; return v_n_;",
                     RETURN.replace("return", "lean_dec(v_n_); return"),
                     "if (v_x_ == 0) {" + RETURN + "} else {return v_x_;}",
                     "if (v_x_ == 0) {" + RETURN + "} else {" + RETURN.replace("lean_uint8_to_nat", "lean_box") + "}"):
            yield snippet(caller, function(text))
        for change in (BODY.replace("return v_r_", "return v_a_"),
                       BODY.replace("lean_dec(v_b_);", "lean_dec(v_a_);"),
                       BODY.replace("v_r_ = ", "lean_dec(v_a_); v_r_ = "),
                       BODY.replace("lean_nat_dec_le", "lean_uint8_dec_le"),
                       BODY.replace("lean_object* v_a_", "uint8_t v_a_"),
                       BODY.replace("l_nat(v_y_)", "lean_box(v_y_)")):
            yield snippet(unit(change, (8, 8)), function())

    work.mkdir()
    total = 0
    for j, (helpers, body, widths, expected) in enumerate(cases(), 1):
        d = work / f"good{j}"
        d.mkdir()
        data = snippet(unit(body, widths), *helpers)
        obj, exe = d/"A.o", d/"A.exe"
        asm = call(tool, "--asm", "l_fn", "-", data=data, cwd=d)
        (d/"A.s").write_bytes(asm)
        call(tool, "--object", "l_fn", "-", obj, data=data, cwd=d)
        call(tool, "--program", "l_fn", "-", exe, data=data, cwd=d)
        require(call(driver, "--disassemble-u64-o", obj, cwd=d) == asm, j)
        call(driver, "--assemble-u64", d/"A.s", d/"B.o", cwd=d)
        call(driver, "--link-u64-o", d/"B.o", d/"B.exe", cwd=d)
        require((d/"B.o").read_bytes() == obj.read_bytes() and (d/"B.exe").read_bytes() == exe.read_bytes(), j)
        mask = (1 << widths[0]) - 1
        for a, b in [(0, 1), (1, 0), (0, 0), (255, 255), (mask, 0), (128, 7),
                     (2**64-1, 2**32), (2**32+1, 2**32+2), (mask+1, 255)]:
            got = call(exe, str(a), str(b), cwd=d)
            require(got == f"{int(expected(a & mask, b & mask))}\n".encode(), a, b, got)
            total += 1
    bad = work / "bad"
    bad.mkdir()
    for i, data in enumerate(negative(), 1):
        for mode, extra in (("--asm", []), ("--object", ["bad.o"]), ("--program", ["bad.exe"])):
            call(tool, mode, "l_fn", "-", *extra, data=data, rc=1, cwd=bad)
            require(not list(bad.iterdir()), i, mode)
    print("PASS -", j, "typed samples,", total, "results,", i, "refusals in each of three modes", flush=True)


def helper(raw):
    # Pin the original definition, including line breaks. The scalar caller
    # and the 1.5 MB module are independently pinned by LIBRARY.tsv.
    start = ("LEAN_EXPORT lean_object* " + HELPER + "(uint8_t v_").encode()
    require(raw.count(start) == 1, HELPER)
    i = raw.index(start)
    body = raw[i:raw.index(b"\nLEAN_EXPORT", i)]
    require(digest(body) == "ece46cbb5b9744f0b5315c09a71b5a5a82310ad1e114cb07c108395d1c3bf53f", HELPER)
    return body


def suite(work, tool, driver, roots, pair=None):
    rows = inventory(True)
    target = rows[50]
    require(target["name"] == TARGET and target["status"] == "unsupported", "unexpected scalar set")
    target.update(status="checked", example_output="1")
    accepted, cache = [], {}
    for i, row in enumerate(rows):
        if not pair and row is not target:
            continue
        d = work/f"m{i:03}"
        d.mkdir()
        path = source(row, roots, cache)
        if compile_one(row, path, d, tool, driver):
            accepted.append(row)
        if i % 32 == 31:
            print(i+1, "of", len(rows), flush=True)
    raw = cache[target["module"]][1]
    obj = helper(raw)
    single = [row for row in accepted if row is not target]
    # The recompiled C uses both original functions, with the ordinary
    # Lean ABI. Only the assembly compiler may unbox the helper result.
    (work/"Cast.c").write_bytes(b"#include <lean/lean.h>\n" + obj + b"\n" + target["body"].encode() + b"\n")
    if pair:
        require(len(accepted) == 201 and len(cache) == 86, "wrong scalar census")
        d = work/"pairs"
        d.mkdir()
        linked = validate_pairs(d, pair, driver, roots)
        _, providers, _ = pairs(roots)
        merged = {r["name"]: r for r in single}
        extra = [r for r in providers if r["name"] not in merged]
        require(len(extra) == 1, "overlapping helper")
        (work/"Provider.c").write_bytes(selected(single + extra))
        (work/"Caller.c").write_bytes((d/"Caller.c").read_bytes())
        merged.update({r["name"]: r for r in linked + [target]})
        accepted = [merged[row["name"]] for row in rows if row["name"] in merged]
        remain = [r["module"]+"\t"+r["name"] for r in rows if r["name"] not in merged]
        (work/"Remaining.tsv").write_bytes(("module\tname\n" + "\n".join(remain) + "\n").encode())
        math = [r for r in accepted if r["module"].startswith("Mathlib.")]
        require(len(remain) == 11 and len({r["module"] for r in accepted}) == 81
                and len(math) == 158 and len({r["module"] for r in math}) == 62, "wrong module count")
        require(counts(accepted) == b"205\n106647835\n", "wrong combined coverage")
        print("PASS - 205 of 216 exports, 81 modules, 11 unsupported", flush=True)
    else:
        require(counts(accepted) == b"1\n65536\n", "wrong CastMode census")
    (work/"Harness.c").write_bytes(harness(accepted))
    return accepted


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tool", type=Path)
    p.add_argument("lean", type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--pair", type=Path, help="also test all 216 exports, including four paired exports")
    p.add_argument("--ir", action="append", type=Path, help="root of pinned module C inputs")
    p.add_argument("--cc")
    p.add_argument("--include", type=Path)
    p.add_argument("--objcopy", default="objcopy")
    a = p.parse_args()
    if (a.pair or a.cc) and not a.ir or a.cc and not a.include:
        p.error("provide --ir for real examples and --include when using --cc")
    top = a.out.resolve()
    top.mkdir()
    exe, lean = a.tool.resolve(strict=True), a.lean.resolve(strict=True)
    boundaries(top/"boundaries", exe, lean)
    if a.ir:
        pair = a.pair.resolve(strict=True) if a.pair else None
        seen = suite(top, exe, lean, [r.resolve(strict=True) for r in a.ir], pair)
        if a.cc:
            objects = []
            for name in (["Provider", "Caller"] if pair else []) + ["Cast", "Harness"]:
                objects.append(name + ".o")
                run(top, [a.cc, "-O2", "-fno-ident", "-I", a.include.resolve(strict=True),
                          "-c", name + ".c", "-o", objects[-1]])
            names = rename(top, seen, a.objcopy)
            run(top, [a.cc, *objects, *names, "-o", "Compare.exe"])
            result = run(top, [top/"Compare.exe"]).replace(b"\r\n", b"\n")
            require(result == counts(seen), result)
            print("PASS -", int(result.splitlines()[1]), "comparisons with original C on the platform ABI")
