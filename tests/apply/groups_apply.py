#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Use the exact same bodies for native assembly and independent C control builds."""
import csv
import json
from pathlib import Path
import sys
from verify_apply import INDEX, TOTAL, BATCHES, digest, unpack, parse, require, save


def groups(inputs, out=None, elf=False, span=2048):
    require(digest((inputs/"Apply.tsv").read_bytes()) == INDEX, "apply catalog")
    pending = []
    parts = 0
    target = "elf" if elf else "coff"
    with (inputs/"Apply.tsv").open(encoding="utf8", newline="") as f:
        rows = csv.DictReader(f, delimiter="\t")
        for batch in range(BATCHES):
            data = unpack((inputs/f"C{batch:03d}.batch").read_bytes())
            if out:
                objects = unpack((out/f"{target}{batch:03d}.obj").read_bytes())
                listing = unpack((out/f"{target}{batch:03d}.asm").read_bytes())
            for j, c in enumerate(data):
                row = next(rows)
                i = batch*512+j
                plan = parse(c)
                require(row["c_sha256"] == digest(c) and plan[0] == row["name"] and i == int(row["number"]), i)
                pending.append((i, plan, c, next(objects) if out else b"", next(listing) if out else b""))
                if len(pending) == span:
                    yield parts, pending
                    pending = []
                    parts += 1
            if out:
                require(next(objects,None) is None and next(listing,None) is None, batch)
        require(next(rows,None) is None and i == TOTAL-1, "rows")
    if pending:
        yield parts, pending


def control(rows):
    return b"#include <lean/lean.h>\n" + b"".join(c+b"\n" for i,plan,c,o,s in rows)


def prepare(inputs, dest):
    dest.mkdir(parents=True)
    results = []
    for n,rows in groups(inputs):
        body = control(rows)
        save(dest/f"Block{n:02d}.c", body)
        results.append([n,len(rows),len(body),digest(body)])
    require(sum(r[1] for r in results) == TOTAL, "count")
    save(dest/"Controls.json", (json.dumps(results,indent=2)+"\n").encode())
    print("PASS C controls", len(results), sum(r[2] for r in results), digest((dest/"Controls.json").read_bytes()))


if __name__=="__main__":
    prepare(Path(sys.argv[1]),Path(sys.argv[2]))
