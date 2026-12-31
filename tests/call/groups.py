#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Partition calls by distance to a terminal callee to avoid symbol conflicts."""
from collections import Counter
import csv
import json
from pathlib import Path
import sys
from verify_call import INDEX, digest, unpack, parse_call, require, save, COLD, recipe


def groups(inputs, out=None, elf=False, span=4096):
    require(digest((inputs/"Calls.tsv").read_bytes()) == INDEX, "call catalog")
    pending = {i: [] for i in [1,2,3]}
    parts = 0
    target = "elf" if elf else "coff"
    with (inputs/"Calls.tsv").open(encoding="utf8", newline="") as f:
        rows = csv.DictReader(f, delimiter="\t")
        for batch in range(390):
            data = unpack((inputs/f"C{batch:04d}.batch").read_bytes())
            if out:
                objects = unpack((out/f"{target}{batch:04d}.obj").read_bytes())
                listing = unpack((out/f"{target}{batch:04d}.asm").read_bytes())
            for j, c in enumerate(data):
                row = next(rows)
                i = batch*512+j
                plan = parse_call(c)
                require(row["c_sha256"] == digest(c) and plan[0] == row["name"] and i == int(row["number"]), i)
                d = int(row["depth"])
                pending[d].append((i, plan, c, next(objects) if out else b"", next(listing) if out else b""))
                if len(pending[d]) == span:
                    yield parts, pending[d]
                    pending[d] = []
                    parts += 1
            if out:
                require(next(objects,None) is None and next(listing,None) is None, batch)
        require(next(rows,None) is None, "rows")
    for d in sorted(pending):
        if pending[d]:
            yield parts, pending[d]
            parts += 1


def calls(rows):
    local = {plan[0] for i,plan,c,o,s in rows}
    targets = {}
    for i,plan,c,o,s in rows:
        t = plan[2]
        require(t not in local and t != COLD, plan)
        require(targets.setdefault(t, len(plan[3])) == len(plan[3]), t)
    require(len(local) == len(rows), len(rows))
    return targets


def control(rows):
    data = [b"#include <lean/lean.h>\n"]
    for target,n in calls(rows).items():
        args = ", ".join(["lean_object*"]*n) or "void"
        data.append(f"extern lean_object* {target}({args});\n".encode())
    for i,plan,c,o,s in rows:
        data.extend([c,b"\n"])
    return b"".join(data)


def prepare(inputs, dest):
    dest.mkdir(parents=True)
    results = []
    for n,rows in groups(inputs):
        body = control(rows)
        save(dest/f"Block{n:02d}.c", body)
        results.append([n,len(rows),len(body),digest(body)])
    require(sum(r[1] for r in results) == 199504, "count")
    save(dest/"Controls.json", (json.dumps(results,indent=2)+"\n").encode())
    print("PASS C controls", len(results), sum(r[2] for r in results), digest((dest/"Controls.json").read_bytes()))


if __name__=="__main__":
    prepare(Path(sys.argv[1]),Path(sys.argv[2]))
