#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Pack direct references from AxiomEdges.lean. No closure or oracle column is stored."""
import argparse
from array import array
from hashlib import sha256
from pathlib import Path
from struct import pack
import sys

MAGIC = b"L4AX01\r\n"
LIMITS = (2097152, 67108864, 134217728)
KINDS = b"atdocirq"


def require(ok, what):
    if not ok:
        raise ValueError(what)


def rows(file):
    with file.open("rb", buffering=1 << 20) as f:
        for i, line in enumerate(f):
            require(line.endswith(b"\n"), (file, i))
            a, b, c, d, _ = line[:-1].removesuffix(b"\r").split(b"\t")
            yield i, a, b, c, d


def payload(v, t):
    nodes = array("I")
    edges = array("I")
    labels = bytearray()
    names = []
    require(nodes.itemsize == 4 and sys.byteorder == "little", "use a little-endian host")

    def append(label, tag, text, index=None):
        require(0 < len(label) <= 4095 and min(label) >= 32 and 127 not in label, label)
        direct = array("I", map(int, text.split(b","))) if text else array("I")
        start = end = len(edges)
        if index is not None:
            lo, hi = nodes[4*index:4*index+2]
            if hi-lo == len(direct) and edges[lo:hi] == direct:
                start, end = lo, hi
            else:
                edges.extend(direct)
                end = len(edges)
        else:
            edges.extend(direct)
            end = len(edges)
        nodes.extend((start, end, len(labels), tag))
        labels.extend(label)
        labels.append(0)

    axioms = []
    for i, key, tag, name, refs in rows(v):
        require(key == str(i).encode() and len(tag) == 1 and tag in KINDS, (i, key, tag))
        names.append(name)
        if tag == b"a":
            require(name not in axioms and b"," not in name, name)
            axioms.append(name)
        append(name, tag[0], refs)
    n = len(names)
    require(n > 0 and len(axioms) <= 128, (n, axioms))
    for i, module, key, name, refs in rows(t):
        j = int(key)
        require(0 <= j < n and names[j] == name and nodes[4*j+3] == ord("t"), (i, name, key))
        append(module, j, refs, j)
    total = len(nodes)//4
    sizes = total, len(edges), len(labels)
    require(all(x <= y for x, y in zip(sizes, LIMITS)) and max(edges, default=0) < n, sizes)
    yield pack("<8s4I", MAGIC, n, total-n, len(edges), len(labels))
    yield nodes
    yield edges
    yield labels


def export(folder, dest):
    h = sha256()
    data = payload(folder/"Vertices.tsv", folder/"Statements.tsv")
    head = next(data)
    with dest.open("xb") as f:
        for block in (head, *data):
            f.write(block)
            h.update(block)
    print(dest.name, dest.stat().st_size, h.hexdigest(), flush=True)


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("folder", type=Path)
    args.add_argument("output", type=Path)
    a = args.parse_args()
    export(a.folder, a.output)
