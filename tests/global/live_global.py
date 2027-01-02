#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the direct-call test table and validate the real runtime observations."""
import argparse
from collections import Counter
import csv
from pathlib import Path
from cases_global import require, save, digest, refs
from verify_global import INDEX, TOTAL

INIT = "92eecb7fd741ce647fba660b7df9b0e7b7a0a640e803db921ed2240d49eb8700"


def load(path, pin):
    require(digest(path.read_bytes()) == pin, path.name)
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def table(index, init, out):
    rows = load(index, INDEX)
    mods = {x["module"]: x["name"] for x in load(init, INIT) if x["name"].startswith("initialize_")}
    roots = list(dict.fromkeys(["Init", "Mathlib", "Lake"]+[r["module"] for r in rows]))
    lines = ["roots:"]+["    .long "+mods[k]+"-." for k in roots]+["roots_end:", ".balign 8", "rows:"]
    for row in rows:
        kind = row["kind"]
        targets = refs(kind, row["base"])
        role = ["load","value","once"].index(kind)
        names = [row["name"], targets[0], targets[1] if role == 2 else None]
        lines.extend("    .long "+(k+"-." if k else "0") for k in names)
        lines.append("    .long "+str(role))
    lines.append("rows_end:")
    raw = ("\n".join(lines)+"\n").encode()
    save(out, raw)
    print("PASS", len(roots), len(rows), digest(raw))


def observe(index, text, out):
    rows = load(index, INDEX)
    trace, end = text.read_text("ascii").splitlines()
    require(len(trace) == len(rows) == TOTAL, "trace length")
    require(end == "PASS 15011 global accessors, 30022 calls", "status")
    known, counts = set(), Counter()
    result = ["number\tbefore\tmodule\tname\tbase"]
    for i, (row, actual) in enumerate(zip(rows, trace, strict=True)):
        k, x = row["kind"], row["base"]
        require(int(row["number"]) == i and actual in {"once":"01","load":"L","value":"V"}[k], i)
        if k == "once":
            require(x not in known or actual == "1", "cell reset")
            known.add(x)
        label = {"0":"cold","1":"warm","L":"load","V":"address"}[actual]
        counts[label] += 1
        result.append("\t".join((str(i), label, row["module"], row["name"], x)))
    raw = ("\n".join(result)+"\n").encode()
    save(out, raw)
    print("PASS", dict(counts), len(known), digest(raw))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("table","observe"))
    for k in ("index", "input", "out"):
        p.add_argument(k, type=Path)
    a = p.parse_args()
    (table if a.mode == "table" else observe)(a.index, a.input, a.out)
