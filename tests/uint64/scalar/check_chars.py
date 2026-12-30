#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare a fixed Mathlib C layout with the original Lean results and unmodified C bodies."""
import argparse
import os
from pathlib import Path
import re

from check_library import compile_one, digest, inventory, rename, require, run, source
from check_scalar import call

HERE = Path(__file__).resolve().parent/"chars"
MODULE = "Mathlib.Tactic.Linter.TextBased.UnicodeLinter"
ORIGINAL = "0b541c5ff6ee26a5d4bd9baf172c1b77f7502b32cba006bb6f49dae2a8d7b39a"
SHAPE = "64c7fd0dde9729ce75723e9d1ae68c283cac6b1287f703d61cc2b428d1a7f21c"
ANSWERS = "c9310e78763f822f05eb1f2897908a631faa534b69d53db9ef76233bf89409ce"
CASES = ("Original", "Edited", "Spread", "Collapsed")
SUFFIXES = ("ASCII_allowedWhitespace", "ASCII_printable", "ASCII_allowed", "isAllowedCharacter")

# Independently recover the constant definitions, not just digit spans.
BOX = re.compile(
    rb"^static lean_object\* _init_(lp_mathlib_\w+___closed__0___boxed__const__\d+)\(void\)\{\n"
    rb"_start:\n\{\nuint32_t (v___x_\d+_); lean_object\* (v___x_\d+_); \n"
    rb"\2 = ([0-9]+);\n\3 = lean_box_uint32\(\2\);\nreturn \3;\n}\n}\n", re.M)


def replace(data, edits):
    out = []
    start = 0
    for i, m in enumerate(BOX.finditer(data)):
        a, b = m.span(4)
        out += [data[start:a], edits.get(i, data[a:b])]
        start = b
    return b"".join(out + [data[start:]])


def model(data):
    boxed = list(BOX.finditer(data))
    require(len(boxed) == 1365 and digest(replace(data, dict.fromkeys(range(1365), b"\0"))) == SHAPE,
            "different module shape")
    chars = {m[1]: int(m[4]) for m in boxed}
    require(len(chars) == 1365 and all(v <= 0x10ffff and not 0xd800 <= v <= 0xdfff
                                      for v in chars.values()), "not a Char")
    # Follow each array's actual references, including the one shared literal.
    parts = []
    used = set()
    for name, size in [(b"ASCII_allowedWhitespace", 2), (b"withVSCodeAbbrev", 1256),
                       (b"othersInMathlib", 97), (b"emojis", 10), (b"unrestricted", 1)]:
        pat = rb"static lean_object\* _init_\w+UnicodeLinter_"+name+rb"___closed__0\(void\)\{(.*?)\n}\n}"
        row, = re.findall(pat, data, re.S)
        refs = re.findall(rb" = (lp_mathlib_\w+___boxed__const__\d+);", row)
        require(len(refs) == row.count(b"lean_array_push(") == size, name)
        parts.append({chars[k] for k in refs})
        used.update(refs)
    require(used == set(chars) and parts[-1] <= parts[1], "changed alias")
    whitespace = parts[0]
    printable = set(range(33, 127))
    ascii_set = whitespace | printable
    all_set = printable.union(*parts, {65038, 65039})
    return {x: sum((1 << i) for i, s in enumerate((whitespace, printable, ascii_set, all_set)) if x in s)
            for x in sorted(all_set)}


def oracle(rows):
    data = (HERE/"Expected.txt").read_bytes().replace(b"\r\n", b"\n")
    require(digest(data) == ANSWERS and data.endswith(b"total 1112064 1461\n"), "Lean output")
    require(data == b"".join(f"{x} {y}\n".encode() for x, y in rows.items())
            + b"total 1112064 1461\n", "Lean and arrays disagree")
    return data


def header(rows, names):
    out = [f"#define N {len(rows)}"]
    for i, name in enumerate(names):
        out += [f"#define ref{i} {name}", f"extern uint8_t ref{i}(uint32_t);",
                f"extern uint64_t asm_{i}(uint64_t);"]
    out.append("static const uint32_t rows[N][2] = {")
    out += [f"{{{x},{bits}}}," for x, bits in rows.items()]
    return ("\n".join(out + ["};"]) + "\n").encode()


def fixture(raw):
    # Keep unmodified definitions and all initialization statements reaching
    # these four real predicates. Only extract from the verified layout.
    parts = raw.splitlines(keepends=True)
    beg = next(i for i, l in enumerate(parts) if l.startswith(b"LEAN_EXPORT uint8_t ")
               and b"allowedWhitespace_spec__0_spec__0(" in l)
    end = next(i for i, l in enumerate(parts) if l.startswith(b"LEAN_EXPORT uint8_t ")
               and b"_isAllowedCharacter(uint32_t);" in l)
    require(beg < end < 1500, "declarations")
    output = [b"#include <lean/lean.h>\n", *parts[beg:end+1]]
    n, i = 0, 1594 - 1
    while i < 16927:
        head = parts[i]
        require(head.endswith(b"){\n"), i+1)
        j, depth = i+1, 1
        while depth:
            depth += parts[j].count(b"{") - parts[j].count(b"}")
            j += 1
        if head.startswith((b"LEAN_EXPORT uint8_t ", b"static lean_object* _init_")):
            n += 1
            output.extend(parts[i:j])
        else:
            require(b"___boxed(" in head, head)
        i = j
    init = parts[17470-1:20207]
    require(i == 16927 and n == 1380 and b"___boxed__const__1 = _init_" in init[0]
            and b"_unrestricted);" in init[-1], "initialization")
    output.extend([b"void init_constants(void) {\n", *init, b"}\n"])
    return b"".join(output)


def variants(raw):
    yield raw
    yield replace(raw, {0: b"9", 1: b"1114111", 2: b"0", 1364: b"65536"})
    yield replace(raw, {i: str(0x10000+i*2).encode() for i in range(1365)})
    yield replace(raw, dict.fromkeys(range(1365), b"0"))


def negatives(raw):
    for x in (b"010", b"+10", b"-10", b"0xa", b"10u", b"10 ", b"1 0", b"",
              b"1114112", b"55296", b"57343", b"4294967296", b"9"*26, b"\0"):
        yield replace(raw, {0: x})
    for a, b in [(b" = 65039;", b" = 65040;"), (b" = lean_box_uint32(", b" = lean_box("),
                 (b"lean_array_push(", b"lean_array_pushX("), (b" = 0;", b" = 1;"),
                 (b"lean_unsigned_to_nat(33u)", b"lean_unsigned_to_nat(32u)"),
                 (b"lean_unsigned_to_nat(126u)", b"lean_unsigned_to_nat(128u)"),
                 (b"lean_uint32_dec_eq(", b"lean_uint32_dec_lt("),
                 (b"// Module: Mathlib.", b"// Module: Edited."),
                 (b"v___x_85_ = lean_box_uint32(v___x_84_);",
                  b"v___x_85_ = lean_box_uint32(v___x_85_);")]:
        require(a in raw, a)
        yield raw.replace(a, b, 1)
    yield raw[:-1]
    yield raw+b" "
    yield raw+b"\r"
    yield raw.replace(b"\n", b"\r", 1)
    yield raw.replace(b"\n", b"\r\r\n", 1)


def validate(top, tool, driver, roots, cases=CASES):
    rows = [r for r in inventory() if r["module"] == MODULE]
    names = [r["name"] for r in rows]
    require(len(rows) == 4 and all(n.endswith(s) for n, s in zip(names, SUFFIXES)), "exports")
    require([r["status"] for r in rows] == ["unsupported", "checked", "unsupported", "unsupported"],
            "baseline")
    cache = {}
    for row in rows:
        source(row, roots, cache)
        require(row["signature"] == "uint8_t(uint32_t)", row["name"])
    _, raw, h = cache[MODULE]
    require(h == ORIGINAL and b"lean-c-chars" in call(tool, "--help", cwd=top), "input")
    require(cases == CASES or cases == CASES[:1], "test selection")
    answers = []
    for tag, data in zip(cases, variants(raw)):
        d = top/tag
        d.mkdir()
        path = d/"Module.c"
        path.write_bytes(data)
        table = model(data)
        if tag == "Original":
            oracle(table)
        (d/"Values.h").write_bytes(header(table, names))
        (d/"Reference.c").write_bytes(fixture(data))
        if tag == "Original":
            require(digest((d/"Reference.c").read_bytes()) ==
                    "fcbdf2a444b046ec9bab5fa1ecaa5a7452df6043db7a7a01870601d1bedd610e", tag)
        completed = []
        for i, row in enumerate(rows):
            unit = d/f"P{i}"
            unit.mkdir()
            item = dict(row, status="checked", example_output=str((table.get(7, 0) >> i) & 1))
            require(compile_one(item, path, unit, tool, driver), tag, i)
            completed.append(item)
            for v in (0, 9, 10, 32, 33, 126, 127, 161, 945, 9989, 0xd800, 0xfe0e, 0xfe0f,
                      0x10000, 0x10ffff, 0x110000, 0xffffffff, 2**32+32):
                result = call(unit/"Linked.exe", str(v), cwd=unit)
                require(result == f"{(table.get(v % 2**32, 0) >> i) & 1}\n".encode(), tag, i, v)
        if tag != "Original":
            for i in range(4):
                same = (d/f"P{i}/Direct.o").read_bytes() == (top/f"Original/P{i}/Direct.o").read_bytes()
                require(same == (i == 1), "incorrect change propagation", tag, i)
        runs = sum((x-1) not in table for x in table)
        print(f"PASS - {tag}: {len(table)} distinct characters, {runs} ranges, four object paths", flush=True)
        answers.append((d, completed))
    return answers


def boundaries(top, tool, name):
    data = (top/"Original/Module.c").read_bytes()
    d = top/"Reject"
    d.mkdir()
    expected = (top/"Original/P3/Record.s").read_bytes()
    for other in (data, b"\xef\xbb\xbf"+data, data.replace(b"\n", b"\r\n")):
        require(call(tool, "--asm", name, "-", cwd=d, data=other) == expected, "normalization")
    for i, bad in enumerate(negatives(data), 1):
        for mode in ("--asm", "--object", "--program"):
            args = [] if mode == "--asm" else ["Partial"]
            call(tool, mode, name, "-", *args, cwd=d, data=bad, rc=1)
            require(not list(d.iterdir()), "partial output", mode, i)
    for other in (name+"___boxed", "l_other", name[:-1]):
        call(tool, "--asm", other, "-", cwd=d, data=data, rc=1)
    (d/"Saved").write_bytes(b"keep")
    for mode in ("--object", "--program"):
        call(tool, mode, name, "-", "Saved", cwd=d, data=data, rc=2)
        require((d/"Saved").read_bytes() == b"keep", "overwritten")
    print(f"PASS - {i} malformed inputs per mode, wrong names, BOM, CRLF and no overwrite", flush=True)


def compare(d, rows, cc, include, assembler, objcopy, sdk=None):
    linux = os.name != "nt"
    for k, src in (("Reference", d/"Reference.c"), ("Compare", HERE/"Compare.c")):
        run(d, [cc, "-O2", "-fno-ident", "-I", include, "-I", d, "-c", src, "-o", k+".o"])
    opts = [] if linux else ["--defsym", "WIN64=1"]
    run(d, [assembler, "--64", *opts, "-o", "Arrays.o", HERE/"Arrays.s"])
    names = rename(d, rows, objcopy)
    run(d, [cc, "Reference.o", "Compare.o", "Arrays.o", *names, "-o", "Compare.exe"])
    require(not run(d, [d/"Compare.exe"]), "unexpected output")
    print("PASS - native C bodies, four generated objects, all 1112064 scalars and ABI controls", flush=True)
    if sdk:
        require(not linux, "the official shared-library test uses Windows x64")
        run(d, [cc, "-O2", "-fno-ident", "-I", d, "-DOFFICIAL_RUNTIME=1", "-c",
                HERE/"Compare.c", "-o", "Official.o"])
        run(d, [cc, "Official.o", "Reference.o", *names, "-L", sdk/"lib/lean",
                "-lInit_shared", "-lleanshared", "-lleanshared_1", "-lleanshared_2", "-lleanshared_3",
                "-o", "Official.exe"])
        env = dict(os.environ)
        env["PATH"] = str(sdk/"bin") + os.pathsep + env.get("PATH", "")
        require(not run(d, [d/"Official.exe"], env=env), "unexpected official output")
        print("PASS - repeated with the official Windows Lean runtime", flush=True)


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
    top.mkdir()
    tool, driver = a.tool.resolve(strict=True), a.lean.resolve(strict=True)
    ready = validate(top, tool, driver, [x.resolve(strict=True) for x in a.ir])
    boundaries(top, tool, ready[0][1][3]["name"])
    if a.cc:
        for d, rows in ready:
            compare(d, rows, a.cc, a.include.resolve(strict=True), a.assembler, a.objcopy,
                    a.windows_sdk.resolve(strict=True) if a.windows_sdk else None)
