#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test two pinned specializations against the original C dispatch and slice traversal."""
import argparse
from itertools import product
import os
from pathlib import Path
import re

from check_library import compile_one, digest, inventory, rename, require, run
from check_scalar import call

HERE = Path(__file__).resolve().parent/"closed"
SRC = ("Mathlib.Basic.Sign.Defs", "ProofWidgets.Data.Html.Jsx", "Mathlib.Order.Defs.PartialOrder")
PINS = ("6eea57e66b76e945d4a07af3903e9ed7c4a7e3345e7939a8507ea156b660106f",
        "daf9bdab5de60dbaf593d22888be2bc2ed31763817a02d2c50851a17f9dc09e7",
        "e874c29655e64c1e474d288c03898ae6657541807ca0875ce5c3d6299435cf3f")
SIGN = "lp_mathlib_SignType_instLinearOrder___lam__2"
LE = "lp_mathlib_SignType_instDecidableLE"
LT = "lp_mathlib_decidableLTOfDecidableLE___redArg"
EQ = "lp_mathlib_decidableEqOfDecidableLE___redArg"
JSX = "lp_proofwidgets_ProofWidgets_Jsx_jsxText___lam__2"
FORBID = "lp_proofwidgets_ProofWidgets_Jsx_jsxTextForbidden___closed__0_value"
HAS = "lp_proofwidgets_String_Slice_contains___at___00ProofWidgets_Jsx_jsxText_spec__0"
LOOP = ("lp_proofwidgets_WellFounded_opaqueFix_u2083___at___00String_Slice_contains___at___"
        "00ProofWidgets_Jsx_jsxText_spec__0_spec__0___redArg")


def files(roots):
    result = []
    for mod, pin in zip(SRC, PINS):
        paths = [root/(mod.replace(".", "/")+".c") for root in roots]
        found = [p.read_bytes().replace(b"\r\n", b"\n") for p in paths if p.is_file()]
        require(found and all(digest(x) == pin for x in found), "missing or changed module", mod)
        result.append(found[0])
    return result


def definition(src, name):
    # All selected entries used below have simple signatures and no literal braces.
    rows = list(re.finditer(rb"^LEAN_EXPORT (?:uint8_t |lean_object\* )"+name.encode()+
                            rb"\([^;\n]*\)\{\n", src, re.M))
    require(len(rows) == 1, name)
    depth = 1
    for ch in re.finditer(rb"[{}]", src[rows[0].end():]):
        depth += 1 if ch[0] == b"{" else -1
        if depth == 0:
            return src[rows[0].start():rows[0].end()+ch.end()]+b"\n"
    raise ValueError(name)


def definitions(src, names):
    return b"".join(definition(src, n) for n in names)


def slots(sign, jsx):
    body = definition(sign, LE)
    start = sign.index(body)
    bits = [start+m.start(1) for m in re.finditer(rb"v___x_\d+_ = ([01]);", body)]
    string = jsx.index(b'.m_data = "{<>}$"')+len(b'.m_data = "')
    line = jsx.index(b"static const lean_ctor_object "+JSX.encode()+b"___closed__0_value")
    limits = [line+m.start(1) for m in re.finditer(rb"\(\(size_t\)\(([0-9])\) << 1",
                                                   jsx[line:jsx.index(b"\n", line)])]
    offsets = list(range(string, string+5))+limits
    require(bytes(sign[i] for i in bits) == b"01110" and
            bytes(jsx[i] for i in offsets) == b"{<>}$05", "unexpected literals")
    return bits, offsets


def change(src, indices, values):
    data = bytearray(src)
    require(len(indices) == len(values), indices)
    for slot, x in zip(indices, values):
        data[slot] = x
    return bytes(data)


def cases(sign, jsx):
    bits, offsets = slots(sign, jsx)
    yield 0, b"01110", sign
    yield 1, b"{<>}$05", jsx
    for values in product(b"01", repeat=5):
        if bytes(values) != b"01110":
            yield 0, bytes(values), change(sign, bits, values)
    for a in range(6):
        for b in range(a, 6):
            values = b" M#M~"+bytes([48+a, 48+b])
            yield 1, values, change(jsx, offsets, values)


def renamed(data, names, i):
    alias = f"T{i}_"
    return (("\n".join(f"#define {n} {alias}{n}" for n in names)+"\n").encode()+data+
            ("\n".join(f"#undef {n}" for n in names)+"\n").encode())


def reference(folder, original):
    sign, jsx, partial = original
    base = b"#include <lean/lean.h>\n"+definitions(partial, (LT, EQ))+definitions(jsx, (LOOP, HAS))
    values = []
    for i, (kind, data, src) in enumerate(cases(sign, jsx)):
        if not kind:
            names = (LE, LE+"___boxed", SIGN)
            selected = definitions(src, names)
        else:
            names = (FORBID, JSX+"___closed__0_value", JSX+"___closed__0", JSX)
            rows = [next(line for line in src.splitlines(keepends=True)
                         if line.startswith(b"static const ") and b" "+name.encode()+b" =" in line)
                    for name in names[:3]]
            selected = b"".join(rows)+definition(src, JSX)
        base += renamed(selected, names, i)
        values.append((i, kind, data))
    (folder/"Reference.c").write_bytes(base)
    lines = []
    for i, kind, v in values:
        ty = "uint32_t" if kind else "uint8_t, uint8_t"
        abi = "uint64_t" if kind else "uint64_t, uint64_t"
        lines.extend([f"extern uint8_t T{i}_{JSX if kind else SIGN}({ty});",
                      f"extern uint64_t asm_{i}({abi});"])
    for kind in (0, 1):
        lines.append("static const struct "+("Slice slices" if kind else "Order orders")+"[] = {")
        for i, ty, val in values:
            if kind == ty:
                payload = [x if kind and j < 5 else x-48 for j, x in enumerate(val)]
                numbers = ",".join(map(str, payload))
                lines.append(f"    {{T{i}_{JSX if kind else SIGN},asm_{i},{{{numbers}}}}},")
        lines.append("};")
    (folder/"Values.h").write_text("\n".join(lines)+"\n", encoding="ascii", newline="\n")


def validate(folder, tool, driver, original):
    index = {r["name"]: r for r in inventory(True)}
    result = []
    for i, (kind, v, data) in enumerate(cases(*original[:2])):
        d = folder/f"P{i}"
        d.mkdir()
        src = d/"Module.c"
        src.write_bytes(data)
        name = JSX if kind else SIGN
        row = index[name].copy()
        require(row["status"] == "unsupported" and row["module"] == SRC[kind], name)
        if kind:
            expected = int(7 not in v[v[5]-48:v[6]-48])
        else:
            # Example inputs to compile_one are 7,2. The first LE uses
            # leaf 3, and the second uses leaf 4.
            expected = 2 if v[3] == 48 else v[4]-48
        row.update(status="checked", example_output=str(expected))
        require(compile_one(row, src, d, tool, driver), name)
        result.append(row)
    require(len(result) == 54, len(result))
    reference(folder, original)
    require(digest((folder/"Reference.c").read_bytes()) ==
            "84f8ccb26170c29866e055070c63f17af7c5e1e53fda7fd4a668cb4be1bae3c0", "original C")
    require(digest((folder/"Values.h").read_bytes()) ==
            "9e2adbf4baf9682099be224db302252d70626d6eb8bada3db4ee460e17fd9227", "values")
    print("PASS - 32 truth tables, 22 slice cases, 54 object and executable round trips", flush=True)
    return result


def negatives(data, kind, loc):
    yield b""
    yield data[:-1]
    yield data+b"\n"
    yield data[:35]+b"\0"+data[36:]
    yield data[:35]+b"\r"+data[36:]
    yield data.replace(b"return ", b"returN ", 1)
    yield data.replace(b"\n", b"\r\r\n", 1)
    yield data.replace(b"LEAN_EXPORT", b"LEAN_EXpORT", 1)
    yield data[:len(data)//2]+b"\\\n"+data[len(data)//2+2:]
    yield b"\xef\xbb\xbf\xef\xbb\xbf"+data
    if kind:
        for ch in (0, 10, 13, 31, 34, 63, 92, 127, 128, 255):
            yield change(data, loc[:1], [ch])
        for limits in (b"06", b"60", b"54", b"0/", b"/1", b"zz"):
            yield change(data, loc[-2:], limits)
        yield data.replace(b".m_size = 6", b".m_size = 7", 1)
        yield data.replace(b"v_a_249_);", b"v_b_250_);", 1)
    else:
        for i in loc:
            yield change(data, [i], b"2")
        yield data.replace(b"v_b_147_ == 1", b"v_b_147_ == 0", 1)
        yield data.replace(b"___boxed), 2, 0", b"___boxed), 1, 0")
        yield data.replace(b"lean_inc_ref(v___x_212_)", b"lean_dec_ref(v___x_212_)")


def boundaries(folder, tool, original):
    d = folder/"Reject"
    d.mkdir()
    count = 0
    for i, (sym, data, loc) in enumerate(zip((SIGN, JSX), original[:2], slots(*original[:2]))):
        expected = (folder/f"P{i}/Record.s").read_bytes()
        for v in (data, b"\xef\xbb\xbf"+data, data.replace(b"\n", b"\r\n")):
            require(call(tool, "--asm", sym, "-", cwd=d, data=v) == expected, "normalization", sym)
        for bad in [*negatives(data, i, loc), original[1-i], original[2]]:
            require(bad != data, count, "unchanged fixture")
            for mode in ("--asm", "--object", "--program"):
                out = [] if mode == "--asm" else ["Partial"]
                call(tool, mode, sym, "-", *out, cwd=d, data=bad, rc=1)
                require(not list(d.iterdir()), sym, "partial output", count)
            count += 1
        for other in (sym+"___boxed", sym[:-1], LE, HAS):
            call(tool, "--asm", other, "-", cwd=d, data=data, rc=1)
        keep = d/("Keep"+str(i))
        keep.write_bytes(b"existing")
        for mode in ("--object", "--program"):
            call(tool, mode, sym, "-", keep.name, cwd=d, data=data, rc=2)
            require(keep.read_bytes() == b"existing", "overwritten")
        keep.unlink()
    print(f"PASS - {count} malformed or unrelated inputs per mode, unknown names, CRLF and BOM", flush=True)


def compare(d, rows, cc, include, assembler, objcopy, sdk=None):
    linux = os.name != "nt"
    for k, src in (("Reference", d/"Reference.c"), ("Compare", HERE/"Compare.c")):
        run(d, [cc, "-O2", "-fno-ident", "-I", include, "-I", d, "-c", src, "-o", k+".o"])
    opts = [] if linux else ["--defsym", "WIN64=1"]
    run(d, [assembler, "--64", *opts, "-o", "Closure.o", HERE/"Closure.s"])
    names = rename(d, rows, objcopy)
    run(d, [cc, "Reference.o", "Compare.o", "Closure.o", *names, "-o", "Compare.exe"])
    require(not run(d, [d/"Compare.exe"]), "unexpected output")
    print("PASS - 26607628 C comparisons with single-closure test support", flush=True)
    if sdk:
        require(not linux, "the official shared-library test uses Windows x64")
        run(d, [cc, "-O2", "-fno-ident", "-I", d, "-DOFFICIAL_RUNTIME=1", "-c",
                HERE/"Compare.c", "-o", "Official.o"])
        run(d, [cc, "Official.o", "Reference.o", *names, "-L", sdk/"lib/lean",
                "-lInit_shared", "-lleanshared", "-lleanshared_1", "-lleanshared_2", "-lleanshared_3",
                "-o", "Official.exe"])
        env = dict(os.environ)
        env["PATH"] = str(sdk/"bin") + os.pathsep + env.get("PATH", "")
        require(not run(d, [d/"Official.exe"], env=env), "official runtime test")
        print("PASS - 26607628 C comparisons with official Windows Lean runtime", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tool", type=Path)
    p.add_argument("lean", type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--ir", required=True, action="append", type=Path)
    p.add_argument("--cc")
    p.add_argument("--as", dest="assembler", default="as")
    p.add_argument("--objcopy", default="objcopy")
    p.add_argument("--include", type=Path)
    p.add_argument("--windows-sdk", type=Path)
    a = p.parse_args()
    if a.cc and not a.include or a.windows_sdk and not a.cc:
        p.error("use --include with --cc, and --cc with --windows-sdk")
    top = a.out.resolve()
    tool, driver = a.tool.resolve(strict=True), a.lean.resolve(strict=True)
    original = files([x.resolve(strict=True) for x in a.ir])
    top.mkdir()
    ready = validate(top, tool, driver, original)
    boundaries(top, tool, original)
    if a.cc:
        compare(top, ready, a.cc, a.include.resolve(strict=True), a.assembler, a.objcopy,
                a.windows_sdk.resolve(strict=True) if a.windows_sdk else None)
