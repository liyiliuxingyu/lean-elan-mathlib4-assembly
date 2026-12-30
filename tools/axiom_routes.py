#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently check shortest-hop certificates from lean-axioms --routes."""
from array import array
from struct import unpack_from
from check_axioms import require


class Graph:
    def __init__(self, data):
        magic, n, r, m, size = unpack_from("<8s4I", data)
        self.n, self.total = n, n+r
        labels = 24+16*self.total+4*m
        require(magic == b"L4AX01\r\n" and len(data) == labels+size, "size")
        self.nodes = memoryview(data)[24:24+16*self.total].cast("I")
        self.edges = memoryview(data)[24+16*self.total:labels].cast("I")
        self.names = data[labels:-1].decode("utf-8").split("\0")
        require(len(self.names) == self.total, "labels")
        self.axes = {self.names[i]: i for i in range(n) if self.nodes[4*i+3] == ord("a")}

    def check(self, target, raw, masks):
        """Check terminal, domain, all edges, optimal distance and tie order."""
        size = self.total
        require(len(raw) == size*4 and len(masks) == size*16, target)
        root = self.axes[target]
        slot = list(self.axes).index(target)
        hops = memoryview(raw).cast("I")
        require(hops[root] == root, target)
        distance = array("i", [-1])*size
        distance[root] = 0
        field, bit = slot//8, 1 << (slot % 8)
        none = 0xffffffff
        longest = reached = 0
        # Every recorded chain must terminate at the requested axiom.
        for i in range(size):
            if not masks[16*i+field] & bit:
                require(hops[i] == none, (i, target))
                continue
            reached += 1
            if distance[i] >= 0:
                continue
            chain, j = [], i
            while distance[j] == -1:
                distance[j] = -2
                chain.append(j)
                j = hops[j]
                require(j < self.n, ("out of range", i, target))
            require(distance[j] >= 0, ("cycle", j, target))
            d = distance[j]
            for vertex in reversed(chain):
                d += 1
                distance[vertex] = d
            longest = max(longest, d)
        # Verify the Bellman equations and the first occurrence at that
        # distance. The mask comparison independently excludes every path
        # starting at an unreachable vertex.
        positions, edges = self.nodes, self.edges
        for i, d in enumerate(distance):
            if d <= 0:
                continue
            j = 4*i
            best = size
            dest = none
            for e in edges[positions[j]:positions[j+1]]:
                k = distance[e]
                if 0 <= k < best:
                    best, dest = k, e
                    if not best:
                        break
            require(best+1 == d and dest == hops[i], ("not shortest", i, d, dest, hops[i]))
        return reached, longest


def verify(tool, folder, audit, masks, key, dest):
    """Produce and check every target occurring in the theorem results."""
    import json
    import re
    import subprocess
    from check_axioms import sha

    data = (folder/(key+".bin")).read_bytes()
    require(sha(data) == audit["graph"] and sha(masks) == audit["masks"], key)
    g = Graph(data)
    rows = {}
    for i, ax in enumerate(sorted({a for cell in audit["dependencies"] for a in cell.split(",") if a})):
        require(re.fullmatch(r"[A-Za-z0-9._-]+", ax) is not None, ax)
        p = subprocess.run([tool, "--routes", ax, folder/(key+".bin")], stdin=subprocess.DEVNULL,
                           capture_output=True, check=True)
        require(not p.stderr, ax)
        reached, longest = g.check(ax, p.stdout, masks)
        name = key+str(i)+".u32"
        with (dest/name).open("xb") as f:
            f.write(p.stdout)
        rows[ax] = [name, sha(p.stdout)]
        print(key, ax, reached, "reachable, maximum distance", longest, flush=True)
    with (dest/(key+".json")).open("x", encoding="utf-8", newline="\n") as f:
        json.dump(rows, f, indent=2)
        f.write("\n")
    return rows


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path
    from check_axioms import GROUPS

    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("exe", "graphs", "inventory", "out"):
        parser.add_argument("--"+flag, type=Path, required=True)
    args = parser.parse_args()
    info = json.loads((args.inventory/"Inventory.json").read_bytes())
    args.out.mkdir()
    paths = {}
    for key in GROUPS:
        paths[key] = verify(args.exe.resolve(strict=True), args.graphs, info["source_graphs"][key],
                            (args.inventory/(key+".masks")).read_bytes(), key, args.out)
    with (args.out/"Routes.json").open("x", encoding="utf-8", newline="\n") as f:
        json.dump(paths, f, indent=2)
        f.write("\n")
