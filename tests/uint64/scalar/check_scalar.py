#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Small independent integer model and boundary tests for lean-c-scalar."""
from pathlib import Path
from itertools import chain as concatenate
import argparse
import subprocess

U = (8, 16, 32, 64)
M = 2**64-1
# Synthetic declarations use the backend's exact spelling. The library
# suite separately checks verbatim generated C from the pinned toolchain.
HEAD = '''// Lean compiler output
// Module: Checks
// Imports: public import Init
#include <lean/lean.h>
#if defined(__clang__)
#pragma clang diagnostic ignored "-Wunused-parameter"
#pragma clang diagnostic ignored "-Wunused-label"
#elif defined(__GNUC__) && !defined(__CLANG__)
#pragma GCC diagnostic ignored "-Wunused-parameter"
#pragma GCC diagnostic ignored "-Wunused-label"
#pragma GCC diagnostic ignored "-Wunused-but-set-variable"
#endif
#ifdef __cplusplus
extern "C" {
#endif
'''
TAIL = '''#ifdef __cplusplus
}
#endif
'''
BASE = "return v_x_;"
ARGS = "xyzwstq"


def require(ok, *detail):
    if not ok:
        raise ValueError(detail)


def call(*args, cwd, data=b"", rc=0):
    p = subprocess.run(args, cwd=cwd, input=data, capture_output=True, timeout=45)
    require(p.returncode == rc, args, p.returncode, p.stdout[:80], p.stderr[:160])
    if rc == 0:
        require(not p.stderr, args, p.stderr[:180])
    else:
        require(not p.stdout and p.stderr, args, p.stdout[:120])
    return p.stdout


def unit(body=BASE, widths=(8,), result=8, name="l_fn"):
    def ty(n):
        return f"uint{n}_t"
    header = f"LEAN_EXPORT {ty(result)} {name}("
    decl = ", ".join(map(ty, widths))
    params = ", ".join(f"{ty(n)} v_{a}_" for n, a in zip(widths, ARGS))
    return (header + decl + ");\n",
            header + params + "){\n_start:\n{\n" + body + "\n}\n}\n")


def source(*units, extra=""):
    return (HEAD + extra + "".join(t for pair in zip(*units) for t in pair) + TAIL).encode()


def locals_test(n):
    decls = "".join(f"uint8_t v_t{i}_;\n" for i in range(n))
    vals = "".join(f"v_t{i}_ = {i % 256};\n" for i in range(n))
    return source(unit(decls + vals + f"return v_t{n-1}_;"))


def chain(n, cycle=False):
    rows = []
    for i in range(n):
        name = "l_fn" if not i else f"lp_g{i}"
        next_fn = "l_fn" if i == n-1 else f"lp_g{i+1}"
        body = f"uint8_t v_r_; v_r_ = {next_fn}(v_x_); return v_r_;"
        rows.append(unit(body if cycle or i < n-1 else BASE, name=name))
    return source(*rows)


def switch():
    return """switch (v_x_) {
case 250: {uint8_t v_a_; v_a_ = 1; return v_a_;}
case 2: {switch (v_y_) {
case 2: {return v_x_;}
default: {return v_y_;} }}
case 51: {return v_y_;}
default: {if (v_x_ == 0) {return v_x_;} else {return v_y_;} }
}"""


def tags():
    return """lean_object* v_b_; lean_object* v_n_; lean_object* v_u_;
v_b_ = lean_box(v_x_);
v_n_ = lean_obj_tag_nat(v_b_);
v_u_ = lean_unsigned_to_nat(127u);
lean_dec(v_b_);
if (v_x_ == 0) {
  lean_dec(v_n_); lean_dec(v_u_); return v_x_;
} else {
  uint8_t v_a_; v_a_ = lean_nat_dec_lt(v_n_, v_u_);
  lean_dec(v_n_); lean_dec(v_u_); return v_a_;
}"""


def invalid_inputs():
    simple = source(unit())
    proto, body = unit()
    for bad in (b"", b"\0", b"\xef\xbb\xbf", simple[1:], simple[:-8], simple + b"#else\n",
                simple + b"\0", simple.replace(b"#include", b"#define"),
                simple.replace(b"LEAN_EXPORT", b"LEAN_EXPORT /* bad */"),
                simple.replace(b"return", b"//return"), simple.replace(b"return", b"goto"),
                simple.replace(b"_start:", b"_next:"), simple.replace(b"v_x_", b"x"),
                simple.replace(b"uint8_t", b"size_t"), simple.replace(b"uint8_t", b"int8_t"),
                simple.replace(b"uint8_t)", b"uint16_t)"), simple.replace(b"uint8_t)", b")"),
                simple.replace(b"uint8_t ", b"uint32_t ", 1), simple.replace(b"_start", b"_st\0art"),
                source((proto, "")), source(("", body)), source(unit(), unit()),
                source((proto*2, body)), source((proto, body*2)),
                source(unit(), extra="#define l_fn other\n"),
                source(unit(), extra='char *s ="incomplete\n'),
                source(unit(), extra='char *s ="abc\\\n'),
                source(unit(widths=(8,)*7)), source(unit(result=16)),
                source(unit(widths=(8, 8))).replace(b"v_y_", b"v_x_"),
                source(unit(widths=(8, 8))).replace(b"uint8_t v_y_", b"uint64_t v_y_"),
                source(unit(widths=(8, 8))).replace(b"uint8_t v_y_", b"lean_object* v_y_"),
                chain(33), chain(1, True), chain(2, True), chain(32, True), locals_test(513)):
        yield bad
    for b in ("", "return 0;", "return v_k_;", "return v_x_; return v_x_;", "goto _start;",
              "if (v_x_ == 1) {return v_x_;}", "if (v_x_ = 1) {return v_x_;} else {return v_x_;}",
              "if (v_x_ = = 1) {return v_x_;} else {return v_x_;}",
              "if (v_x_ == 256) {return v_x_;} else {return v_x_;}",
              "if (v_x_ == 1) {uint8_t v_c_; v_c_ = 2; return v_c_;} else {return v_c_;}",
              "if (v_x_ == 1) {return v_x_;} else {}",
              "uint8_t v_x_; return v_x_;", "uint8_t v_z_; return v_x_;",
              "uint8_t v_z_; return v_z_;", "uint8_t v_z_; v_z_ = 1; v_z_ = 2; return v_z_;",
              "uint8_t v_z_; v_z_ = lean_uint8_neg(v_z_); return v_z_;",
              "uint8_t v_z_; v_z_ = lean_uint16_neg(v_x_); return v_z_;",
              "uint8_t v_z_; v_z_ = lean_uint8_add(v_x_); return v_z_;",
              "uint8_t v_z_; v_z_ = lean_uint8_neg(v_x_,v_x_); return v_z_;",
              "uint8_t v_z_; v_z_ = lean_uint8_to_uint32(v_x_); return v_z_;",
              "uint8_t v_z_; v_z_ = lean_box(v_x_); return v_z_;",
              "uint8_t v_z_; v_z_ = lp_missing(v_x_); return v_z_;",
              "uint8_t v_z_; v_z_ = custom(v_x_); return v_z_;",
              "uint8_t v_z_; v_z_ = v_x_ + 1; return v_z_;",
              "v_x_ = 1; return v_x_;", "lean_dec(v_x_); return v_x_;",
              "lean_object* v_z_; v_z_ = lean_alloc_ctor(v_x_); return v_x_;",
              "lean_object* v_z_; v_z_ = lean_box(v_x_); lean_dec(v_z_); lean_dec(v_z_); return v_x_;",
              "lean_object* v_z_; v_z_ = lean_box(v_x_); return v_z_;",
              "lean_object* v_z_; v_z_ = 1; return v_x_;",
              "lean_object* v_z_; v_z_ = lean_obj_tag_nat(v_x_); return v_x_;",
              tags().replace("127u", "127"), tags().replace("127u", "4294967296u"),
              tags().replace("v_n_ = ", "lean_dec(v_b_); v_n_ = ", 1),
              tags().replace("lean_nat_dec_lt", "lean_uint8_dec_lt"),
              tags().replace("v_a_ = ", "lean_dec(v_n_); v_a_ = ", 1),
              tags().replace("lean_box", "lean_uint8_to_nat")):
        yield source(unit(b))
    for w in U:
        suffix = "ULL" if w == 64 else ""
        for bad in ["-1", "01", "0x1", "1.0", "1UL", str(2**w)+suffix, "4ull", "18446744073709551616ULL"]:
            yield source(unit(f"uint{w}_t v_b_; v_b_ = {bad}; return v_b_;", (w,), w))
    for orig, bad in [("case 51", "case 2"), ("case 51", "case 256"), ("case 2:", "case 0x01:"),
                      ("case 250:", ""), ("case 250:", "default:"),
                      ("default:", "case 200:"), ("case 51:", "case 51: break;"),
                      ("case 2:", "case 2: case 10:"), ("switch (v_y_)", "switch (v_z_)")]:
        yield source(unit(switch().replace(orig, bad), (8, 8)))
    for args in ("", "v_x_,v_x_"):
        yield source(unit(f"uint8_t v_r_; v_r_ = lp_dep({args}); return v_r_;"), unit(name="lp_dep"))
    caller = unit("uint8_t v_r_; v_r_ = lp_dep(v_x_); return v_r_;")
    yield source(caller, unit(widths=(16,), result=16, name="lp_dep"))
    yield source(caller, unit(name="lp_dep"), unit(name="lp_dep"))
    yield source(caller, unit("uint8_t v_r_; v_r_ = l_fn(v_x_); return v_r_;", name="lp_dep"))
    yield source(unit("if (v_x_ == 0) {return v_x_;} else {return v_x_;}", (64,), 64))
    yield source(unit("lean_object* v_z_; v_z_ = lean_box(v_x_); return v_x_;", (64,), 64))

def arithmetic():
    for n in U:
        mask = 2**n-1
        for op, fun in [
            ("add", lambda a, b: a+b), ("sub", lambda a, b: a-b), ("mul", lambda a, b: a*b),
            ("div", lambda a, b: a//b if b else 0), ("mod", lambda a, b: a%b if b else a),
            ("land", lambda a, b: a & b), ("lor", lambda a, b: a | b), ("xor", lambda a, b: a ^ b),
            ("neg", lambda a, b: -a), ("complement", lambda a, b: ~a),
            ("shift_left", lambda a, b: a << (b % n)), ("shift_right", lambda a, b: a >> (b % n)),
            ("dec_eq", lambda a, b: a == b), ("dec_lt", lambda a, b: a < b),
            ("dec_le", lambda a, b: a <= b),
        ]:
            args = "v_x_" if op in ("neg", "complement") else "v_x_,v_y_"
            result = 8 if op.startswith("dec_") else n
            body = f"uint{result}_t v_r_; v_r_ = lean_uint{n}_{op}({args}); return v_r_;"
            tests = [(x, y) for x, y in [(0, 0), (M, 0), (mask, 1), (mask, mask),
                                         (M-2, n), (mask//2+1, n+1), (7, 3), (1, M)]]
            yield source(unit(body, (n, n), result)), [
                ((x, y), fun(x & mask, y & mask) & mask) for x, y in tests]
        for k in U:
            if k == n:
                continue
            body = f"uint{k}_t v_r_; v_r_ = lean_uint{n}_to_uint{k}(v_x_); return v_r_;"
            yield source(unit(body, (n,), k)), [((x,), x & min(mask, 2**k-1)) for x in (M, 0, 260, 2**32+9)]
        literal = str(mask) + ("ULL" if n == 64 else "")
        body = f"uint{n}_t v_r_; v_r_ = {literal}; return v_r_;"
        yield source(unit(body, (), n)), [((), mask)]
    for n in U[:3]:
        for op, fun in [("lt", int.__lt__), ("le", int.__le__), ("eq", int.__eq__)]:
            body = f"""lean_object* v_a_; lean_object* v_b_; uint8_t v_r_;
v_a_ = lean_uint{n}_to_nat(v_x_); v_b_ = lean_uint{n}_to_nat(v_y_);
v_r_ = lean_nat_dec_{op}(v_a_, v_b_); lean_dec(v_a_); lean_dec(v_b_); return v_r_;"""
            yield source(unit(body, (n, n))), [((x, y), int(fun(x % (2**n), y % (2**n))))
                                               for x, y in [(M, 0), (0, 1), (M, M), (2**n, 0)]]


def good():
    yield from arithmetic()
    yield source(unit(switch(), (8, 8))), [((250, 3), 1), ((258, 2), 2), ((2, 6), 6),
                                           ((51, 27), 27), ((256, 5), 0), ((3, M), 255)]
    yield source(unit(tags())), [((n,), int(0 < n % 256 < 127)) for n in (0, 1, 126, 127, 128, 257, M)]
    yield chain(32), [((M,), 255)]
    yield locals_test(512), [((7,), 255)]
    yield source(unit("uint8_t v_y_; v_y_ = lp_y(); return v_y_;"),
                 unit("uint8_t v_y_; v_y_ = 9; return v_y_;", (), name="lp_y")), [((3,), 9)]
    widths = (64, 32, 16, 8, 8, 16)
    args = "v_x_, v_y_, v_z_, v_w_, v_s_, v_t_"
    yield source(unit(f"uint16_t v_r_; v_r_ = lp_y({args}); return v_r_;", widths, 16),
                 unit("uint16_t v_r_; v_r_ = lean_uint16_sub(v_t_, v_z_); return v_r_;",
                      widths, 16, "lp_y")), [((9, M, M, 1, 2, 6), 7), ((0, 0, 1, 2, 3, 7), 6)]


def check(tool, driver, root, flow=False, tags=False):
    bad, examples = invalid_inputs(), good()
    if flow or tags:
        from check_flow import invalid_joins, valid_joins
        bad = concatenate(bad, invalid_joins())
        examples = concatenate(examples, valid_joins())
    root.mkdir()
    def run(*args, **kw):
        return call(*args, cwd=root, **kw)
    expect = b"lean-c-tags" if tags else (b"lean-c-flow" if flow else b"lean-c-scalar")
    require(expect in run(tool, "--help"), "help")
    before = source(unit())
    code = run(tool, "--asm", "l_fn", "-", data=before)
    for data in (before, b"\xef\xbb\xbf"+before, before.replace(b"\n", b"\r\n"),
                 source(unit(), extra='const char *str = "#\\"more";\n')):
        require(run(tool, "--asm", "l_fn", "-", data=data) == code, "line endings")
    for i, data in enumerate(bad, 1):
        for mode in ["--object", "--program"] if i % 8 == 1 else ["--object"]:
            try:
                run(tool, mode, "l_fn", "-", "Rejected", data=data, rc=1)
            except ValueError as err:
                raise ValueError("case", i, mode, data[480:820]) from err
            require(not (root/"Rejected").exists(), i, "partial output")
    for name in ["l_absent", "l_fn_extra", "lp_fn"]:
        run(tool, "--asm", name, "-", data=before, rc=1)
    for name in ["l_"+("a"*254), "l_a.b", "l_#", "l_"]:
        run(tool, "--asm", name, "-", data=before, rc=2)
    (root/"Existing").write_bytes(b"do not replace")
    for mode in ["--object", "--program"]:
        run(tool, mode, "l_fn", "-", "Existing", data=before, rc=2)
        require((root/"Existing").read_bytes() == b"do not replace", mode)
    print(f"PASS - {i} invalid inputs, bad names, no overwrite, BOM and CRLF", flush=True)
    cases = 0
    for j, (data, vectors) in enumerate(examples, 1):
        folder = root/str(j)
        folder.mkdir()
        (folder/"Input.c").write_bytes(data)
        obj = folder/"Direct.o"
        exe = folder/"Program.exe"
        run(tool, "--object", "l_fn", "-", obj, data=data)
        run(tool, "--program", "l_fn", "-", exe, data=data)
        if j == 1 or j % 10 == 0 or j > 84:
            for mode, expected in [("--object", obj), ("--program", exe)]:
                raw = run(tool, mode, "l_fn", "-", "-", data=data)
                require(raw == expected.read_bytes(), j, mode)
            listing = run(driver, "--disassemble-u64-o", obj)
            require(listing == run(tool, "--asm", "l_fn", "-", data=data), j, "listing")
            (folder/"Code.s").write_bytes(listing)
            run(driver, "--assemble-u64", folder/"Code.s", folder/"Again.o")
            require(obj.read_bytes() == (folder/"Again.o").read_bytes(), j, "round trip")
        for args, expected in vectors:
            actual = run(exe, *map(str, args))
            require(actual == f"{expected}\n".encode(), j, data[480:1024], args, expected, actual)
            cases += 1
        run(exe, *["0"]*(len(vectors[0][0])+1), rc=2)
        if vectors[0][0]:
            run(exe, rc=2)
        if j % 16 == 0:
            print(j, "programs verified", flush=True)
    print(f"PASS - {j} scalar programs and {cases} results using the independent integer model")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", type=Path)
    parser.add_argument("lean", type=Path)
    parser.add_argument("--out", required=True, type=Path, help="a new folder")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--tags", action="store_true", help="run the complete flow suite with lean-c-tags")
    mode.add_argument("--flow", action="store_true", help="exercise a lean-c-flow build")
    a = parser.parse_args()
    check(a.compiler.resolve(strict=True), a.lean.resolve(strict=True), a.out.absolute(), a.flow, a.tags)
