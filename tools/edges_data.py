#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Join the direct reference lists with the assembly graph for the offline page."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

PIN = "3f439b3c5511a15bce5c61893c5bc05647bb5566d8fc4bb47d39b27788cef880"
GRAPH = "52f80bc5bf8114b195931f7926e69ee7c24e49905e83ea28977e44cc3817a5c6"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def decode(name):
    # The only escape present in these six modules is %25.
    require("%" not in name.replace("%25", ""), name)
    return name.replace("%25", "%")


def data(refs, graph, table):
    refs = refs.replace(b"\r\n", b"\n")
    require(sha256(refs).hexdigest() == PIN and sha256(graph).hexdigest() == GRAPH, "Init.Core")
    n, count, size, nbytes = struct.unpack_from("<4I", graph, 8)
    require((n, count, size, nbytes) == (4504, 662, 48227, 110299), "graph size")
    rec = list(struct.iter_unpack("<4I", graph[24:24+16*(n+count)]))
    edges = struct.unpack_from(f"<{size}I", graph, 24+16*(n+count))
    names = graph[-nbytes:].decode().split("\0")[:-1]
    require(len(names) == len(rec) and len(set(names[:n])) == n, "names")
    numbers = {name: i for i, name in enumerate(names[:n])}
    items = []
    kinds = {"type": 0, "value": 1, "constructor": 1}
    for i, block in enumerate(refs.decode().split("@\t")[1:]):
        mod, head, row, *fields = block.splitlines()
        tag, key = row.split("\t")
        lo, hi, _, code = rec[i]
        require(head == "kind\tdeclaration" and code == ord(tag) and names[i] == decode(key), i)
        cols = [[], []]
        for line in fields:
            k, v = line.split("\t")
            require(k == "type" or (k == "constructor" if tag == "i" else k == "value"), key)
            cols[kinds[k]].append(numbers[decode(v)])
        require(tuple(cols[0]+cols[1]) == edges[lo:hi], i)
        items.append([key, mod, tag, *cols, -1, []])
    require(len(items) == n, "missing rows")
    lines = table.decode().splitlines()
    require(len(lines) == count+1 and lines[0] == "id\tmodule\ttheorem\taxioms", "table")
    for i, s in enumerate(lines[1:]):
        ident, mod, thm, mask = s.split("\t")
        lo, hi, _, idx = rec[n+i]
        require(names[n+i] == mod and thm == names[idx] and ident == str(i), thm)
        require(items[idx][1:3] == [mod, "t"] and rec[idx][:2] == (lo, hi), thm)
        axes = [numbers[name] for name in mask.split(",")] if mask else []
        require(all(items[j][2] == "a" for j in axes), thm)
        items[idx][5:] = i, axes
    # Independently walk the reachable declarations for each theorem. The
    # assembly solver works on SCCs, so this is a different traversal.
    for i, item in enumerate(items):
        if item[2] != "t":
            continue
        todo, seen, axes = [i], set(), set()
        while todo:
            j = todo.pop()
            if j in seen:
                continue
            seen.add(j)
            if items[j][2] == "a":
                axes.add(j)
            todo.extend(items[j][3])
            todo.extend(items[j][4])
        require(item[5] >= 0 and axes == set(item[6]), (i, axes))
    body = json.dumps(items, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    return ("const declarations="+body+";\n").encode()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("refs", "graph", "table", "output"):
        p.add_argument("--"+key, type=Path, required=True)
    a = p.parse_args()
    b = data(a.refs.read_bytes(), a.graph.read_bytes(), a.table.read_bytes())
    with a.output.open("xb") as f:
        f.write(b)
    print("Verified 4504 declarations, 48227 references, 662 axiom lists", sha256(b).hexdigest())
