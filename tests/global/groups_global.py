#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Group exact C definitions, canonical objects and listings for independent link tests."""
import json
from pathlib import Path
import sys
from cases_global import save, require, digest, unpack, records, refs

SPAN = 2048
TRIALS = 4


def groups(inputs, out=None, elf=False):
    data = list(records((inputs/"Capture.bin").read_bytes()))
    target = "elf" if elf else "coff"
    for n, start in enumerate(range(0, len(data), SPAN)):
        cases = data[start:start+SPAN]
        objects, listings = [], []
        if out:
            for block in range(start//512, (start+len(cases)+511)//512):
                objects.extend(unpack((out/f"{target}{block:03d}.obj").read_bytes()))
                listings.extend(unpack((out/f"{target}{block:03d}.asm").read_bytes()))
        else:
            objects, listings = [None]*len(cases), [None]*len(cases)
        yield n, [(i, (fn, kind, x), c, b, s) for (i, _, _, fn, kind, x, _, _, c), b, s in
                  zip(cases, objects, listings, strict=True)]


def control(rows):
    declarations = {}
    constants = {}
    bodies = []
    for _, (_, kind, x), body, _, _ in rows:
        keys = refs(kind, x)
        if kind == "value":
            decl, body = body.split(b"\n", 1)
            constants[x] = decl
            declarations[x+"_value"] = f"#define {x}_value {keys[0]}\nextern const lean_object {keys[0]};"
        if kind == "once":
            declarations[x] = (f"#define {x} {keys[0]}\nextern lean_object* {keys[0]};\n"
                               f"#define {x}_once {keys[1]}\nextern lean_once_cell_t {keys[1]};\n"
                               f"#define _init_{x} {keys[2]}\nextern lean_object* {keys[2]}(void);")
        if kind == "load":
            qual = "const " if b"((lean_object*)" in body else ""
            declarations[x] = f"extern {qual}lean_object* {x};"
        bodies.append(body)
    return (b"#include <lean/lean.h>\n" + ("\n".join(declarations.values())+"\n").encode()
            + b"".join(b+b"\n" for b in [*constants.values(), *bodies]))


def dispatch(rows):
    lines = [".data", ".balign 16", "table:"]
    deps = {}
    count = 0
    for i, (fn, kind, x), _, _, _ in rows:
        role = ["load", "value", "once"].index(kind)
        names = refs(kind, x)
        base = names[0]
        token, init = ("0", "0") if role != 2 else names[1:3]
        if base not in deps:
            deps[base] = (i, role, token, init)
        uid, t, tok, cb = deps[base]
        require((t, tok, cb) == (role, token, init), base)
        lines.append(f"    .quad {fn}, {base}, {token}, {init}, .Lobj{uid}, {i}, {role}")
        count += int(role == 2)
    lines.extend(["table_end:", ".balign 16", "second: .quad 0x12ab,0x43ae"])
    for base, (uid, role, tok, cb) in deps.items():
        lines += [".balign 16", f".Lobj{uid}: .quad {uid+1},0x77a", f".globl {base}",
                  f"{base}: .quad "+("0x1234,0xabcd" if role == 1 else "0")]
        if role == 2:
            lines += [f".globl {tok}", f"{tok}: .quad 0", ".text", f".globl {cb}", cb+":",
                      f"    lea rax, [rip+.Lobj{uid}]", "    ret", ".data"]
    result = f"PASS globals {rows[0][0]}..{rows[-1][0]} functions={len(rows)} calls={len(rows)*TRIALS} cold={count*2}"
    lines.extend([f".equ EXPECTED_COLD,{count*2}", f'success: .ascii "{result}\\n"', ".equ success_size,.-success"])
    return ("\n".join(lines)+"\n").encode(), (result+"\n").encode(), len(rows)*TRIALS, count*2


def prepare(inputs, dest):
    dest.mkdir(parents=True)
    results = []
    for n, rows in groups(inputs):
        body = control(rows)
        save(dest/f"Block{n:02d}.c", body)
        results.append([n, len(rows), len(body), digest(body)])
    require(sum(r[1] for r in results) == 15011, "count")
    save(dest/"Controls.json", (json.dumps(results, indent=2)+"\n").encode())
    print("PASS C controls", len(results), sum(r[2] for r in results), digest((dest/"Controls.json").read_bytes()))


if __name__ == "__main__":
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
