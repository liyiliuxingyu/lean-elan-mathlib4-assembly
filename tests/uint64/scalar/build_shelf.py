#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Produce 212 independent assembler records from the fixed 216-entry ABI list."""
import argparse
import os
from pathlib import Path
import re

from check_library import compile_one, inventory, source, types, require, digest
from check_pairs import prepare, CASES

ROOT = Path(__file__).resolve().parents[3]
SCALAR = Path(__file__).resolve().parent
SUFFIX = ".exe" if os.name == "nt" else ""
IDLE = {3: "filesystem", 9: "unreachable", 55: "unreachable", 203: "unreachable"}
EXTRA = {
    50: ("tags", "1"), 68: ("closed", "0"), 215: ("closed", "1"),
    168: ("chars", "0"), 170: ("chars", "0"), 171: ("chars", "0"),
    204: ("ctz", "2"), 205: ("ctz", "2"),
}
TRIAL = (7, 2, 3)


def census(roots):
    calls, dependencies, paths = prepare(roots)
    rows, cache = inventory(True), {}
    for i, row in enumerate(rows):
        row.update(id=i, key=f"G{i:03}", provider=None)
        row["path"] = source(row, roots, cache)
        if i in EXTRA:
            kind, result = EXTRA[i]
            require(row["status"] == "unsupported", i)
            row.update(compiler=kind, status="checked", example_output=result)
        elif row["status"] == "checked":
            row["compiler"] = "tags"
    for (i, dep, answer), call, pair in zip(CASES, calls, paths):
        row = rows[i]
        require(row["name"] == call["name"] and row["path"] == pair[0], i)
        row.update(compiler="pair", provider=pair[1], status="checked", example_output=answer)
    active = [r for r in rows if r["status"] == "checked"]
    require(len(rows) == len({r["name"] for r in rows}) == 216, "inventory")
    require([r["id"] for r in rows if r not in active] == list(IDLE), "external calls")
    require(len(active) == 212 and len({x["module"] for x in active}) == 83, "census")
    return rows



def registry(rows, out):
    """PC-relative branches and table offsets keep the driver self contained."""
    table = ["# Generated from the pinned LIBRARY.tsv", ".Lrecords:"]
    data, dispatch, cases, expected, listing = [], [".text", ".Ldispatch:"], [], [], []
    for r in rows:
        i, k, name = r["id"], r["key"], r["name"]
        require(re.fullmatch("[a-zA-Z0-9_]+", name) and len(name) < 256, name)
        result, args = types(r["signature"])
        widths = [int(t[4:-2]) for t in args]
        require(len(args) <= 3 and set(widths) <= {8, 32, 64}, i)
        mode = 2 if i == 3 else 3 if i in IDLE else 1 if i in (204, 205) else 0
        tag = ["scalar", "nonzero", "filesystem", "unreachable"][mode]
        line = f'{i:03}  {r["module"]}  {name}  {r["signature"]}  {tag}\n'
        listing.append(line)
        detail = f'SHA256 of C module  {r["file_sha256"]}\n'
        if mode < 2:
            params = "".join(" "+str(n) for n in TRIAL[:len(args)])
            value = int(r["example_output"])
            require(0 <= value <= 255, i)
            cases.append(f"{i}{params}\n")
            expected.append(f"{value}\n")
            detail += f'Assembly  Records/{k}.s     Compiler  lean-c-{r["compiler"]}\n'
            detail += f"Example   Lean216 {i}{params}  ->  {value}\n"
            if mode == 1:
                detail += "First argument must be nonzero.\n"
            dispatch.extend([f"    cmp r12d,{i}", "    jne 1f", f"    jmp {k}_lean_u64_eval", "1:"])
        else:
            value = 0
            detail += ("Use RootProbe to query Mathlib in the current directory.\n" if mode == 2 else
                       "Empty input type. There is no ordinary return value.\n")
        table.append(f"    .long .Lline{k}-.Lrecords, .Linfo{k}-.Lrecords, .Lname{k}-.Lrecords")
        table.append("    .byte "+",".join(map(str, [len(args), *widths, *([0]*(3-len(args))), mode, value, 0, 0])))
        for field, content in [("line", line), ("info", detail), ("name", name)]:
            require(all(32 <= ord(x) < 127 and x not in '"\\' or x == '\n' for x in content), k)
            quoted = content.replace("\n", "\\n")
            data.append(f'.L{field}{k}: .asciz "{quoted}"')
    dispatch.append("    ud2")
    require(len(cases) == 212 and len("".join(listing)) < 65536, "output bound")
    for dest, text in [("Registry.inc", "\n".join(table+data+dispatch)+"\n"),
                       ("Index.txt", "".join(listing)), ("Examples.txt", "".join(cases)),
                       ("Expected.txt", "".join(expected))]:
        (out/dest).write_bytes(text.encode("ascii"))

def build(rows, out, driver, tools):
    out.mkdir()
    asm, native = out/"Records", out/"Units"
    asm.mkdir()
    native.mkdir()
    registry(rows, out)
    total = 0
    for row in rows:
        if row["id"] in IDLE:
            continue
        k = row["key"]
        work = native/k
        work.mkdir()
        program = tools/("lean-c-"+row["compiler"]+SUFFIX)
        require(compile_one(row, row["path"], work, program, driver, row["provider"]), k)
        (asm/(k+".s")).write_bytes((work/"Record.s").read_bytes())
        (out/(k+".o")).write_bytes((work/"Second.o").read_bytes())
        total += 1
        if not total % 32:
            print("Validated", total, flush=True)
    require(total == 212, total)
    print("PASS - 212 assembler, object and executable round trips in 83 modules")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ir", type=Path, required=True, action="append")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--driver", type=Path, required=True)
    p.add_argument("--tools", type=Path, required=True)
    a = p.parse_args()
    build(census([v.resolve(strict=True) for v in a.ir]), a.out.resolve(),
          a.driver.resolve(strict=True), a.tools.resolve(strict=True))
