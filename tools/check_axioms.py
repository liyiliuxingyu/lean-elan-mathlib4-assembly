#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare every native mask and theorem table with the independent Lean column."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import zip_longest
import json
from pathlib import Path
from struct import unpack_from
import subprocess

GROUPS = ("Mathlib", "Lake", "Leanc", "LeanChecker", "LeanExport", "LeanIR")
HEADER = b"id\tmodule\ttheorem\taxioms\n"


def require(condition, what):
    if not condition:
        raise ValueError(what)


def sha(data):
    return sha256(data).hexdigest()


def split(line):
    return line[:-1].removesuffix(b"\r").split(b"\t")


def members(cell):
    return cell.split(b",") if cell else []


def compare(key, origin, graph, masks, table, consume=None):
    print("Checking", key, flush=True)
    data = masks.read_bytes()
    with graph.open("rb") as f:
        magic, n, r, m, labels = unpack_from("<8s4I", f.read(24))
    require(magic == b"L4AX01\r\n" and len(data) == 16*(n+r), key)
    require(graph.stat().st_size == 24+16*(n+r)+4*m+labels, key)
    with (origin/"Vertices.tsv").open("rb", buffering=1 << 20) as f:
        axes = {a: c for a, tag, c, _, _ in map(split, f) if tag == b"a"}
    ids = {a: 1 << i for i, a in enumerate(axes)}
    names = {name: ids[a] for a, name in axes.items()}
    require(len(names) == len(axes) <= 128, key)
    want = {b"": b"\0"*16}

    def encode(cell, lookup):
        if cell not in want:
            mask = 0
            for part in members(cell):
                bit = lookup[part]
                require(not mask & bit, part)
                mask |= bit
            want[cell] = mask.to_bytes(16, "little")
        return want[cell]

    with (origin/"Vertices.tsv").open("rb", buffering=1 << 20) as f:
        count = 0
        for row in f:
            a, _, name, _, official = split(row)
            lo = count*16
            require(int(a) == count and data[lo:lo+16] == encode(official, ids),
                    ("constant", key, count, name, official))
            count += 1
        require(count == n, (count, n))
    want.clear()
    histogram = Counter()
    changed = []
    with (origin/"Statements.tsv").open("rb", buffering=1 << 20) as f, table.open("rb") as g:
        require(next(g) == HEADER, "bad TSV header")
        count = 0
        for a, b in zip_longest(f, g):
            require(a and b, "truncated statement stream")
            mod, target, name, _, official = split(a)
            index, module, theorem, computed = split(b)
            require((int(index), module, theorem) == (count, mod, name), (key, count, name))
            lo = 16*(n+count)
            got = data[lo:lo+16]
            require(got == encode(official, names) and got == encode(computed, names),
                    ("statement", key, count, name, official, computed))
            pos = 16*int(target)
            if got != data[pos:pos+16]:
                mask = int.from_bytes(data[pos:pos+16], "little")
                other = ",".join(k.decode() for k, bit in names.items() if bit & mask)
                changed.append([count, mod.decode(), name.decode(), computed.decode(), other])
            labels = b",".join(sorted(members(computed)))
            histogram[labels.decode()] += 1
            if consume:
                consume(key, index, module, theorem, computed, labels)
            count += 1
        require(count == r, (count, r))
    info = dict(constants=n, statements=r, stored_edges=m, axiom_vertices=len(axes),
                table=sha(table.read_bytes()), masks=sha(data), graph=sha(graph.read_bytes()),
                dependencies=histogram, per_record_changes=changed)
    print("PASS", n, "constants,", r, "theorems,", len(changed), "per-record changes", flush=True)
    return info


def execute(exe, graph, dest, key):
    outputs = []
    for flag in ("masks", "table"):
        p = dest/(key+"."+flag)
        with p.open("xb") as f:
            subprocess.run([exe, "--"+flag, graph], stdin=subprocess.DEVNULL, stdout=f, check=True)
        outputs.append(p)
    text = subprocess.check_output([exe, "--digest", graph], stdin=subprocess.DEVNULL)
    require(text == sha(outputs[0].read_bytes()).encode()+b"\n", key)
    return outputs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir()
    graph = a.graph.resolve(strict=True)
    masks, table = execute(a.exe.resolve(strict=True), graph, a.out, graph.stem)
    result = compare(graph.stem, a.reference, graph, masks, table)
    (a.out/"Check.json").write_text(json.dumps(result, indent=2, sort_keys=True)+"\n", encoding="utf-8")
