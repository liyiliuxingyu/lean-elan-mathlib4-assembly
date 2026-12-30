#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise the assembly graph and shortest-path code without a Lean installation."""
import argparse
from collections import deque
from hashlib import sha256
from pathlib import Path
from random import Random
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"tools"))
from axiom_graph import MAGIC, export, require
from axiom_routes import Graph


def make(vertices, theorems):
    records, edges, strings = bytearray(), [], bytearray()
    for tag, label, refs in vertices+theorems:
        k = ord(tag) if isinstance(tag, str) else tag
        start = len(edges)
        edges.extend(refs)
        records.extend(struct.pack("<4I", start, len(edges), len(strings), k))
        strings.extend(label.encode()+b"\0")
    return (struct.pack("<8s4I", MAGIC, len(vertices), len(theorems), len(edges), len(strings))
            +records+struct.pack("<%dI" % len(edges), *edges)+strings)


def oracle(vertices, theorems):
    """Simple breadth-first search from each node, independent of SCCs."""
    axes = [i for i, (tag, _, _) in enumerate(vertices) if tag == "a"]
    combined = vertices+theorems
    masks, routes = bytearray(), {i: [] for i in axes}
    for i in range(len(combined)):
        q = deque([i])
        first = {i: i}
        while q:
            j = q.popleft()
            for ref in combined[j][2]:
                if ref not in first:
                    first[ref] = ref if j == i else first[j]
                    q.append(ref)
        bits = 0
        for k, a in enumerate(axes):
            if a in first:
                bits |= 1 << k
            routes[a].append(first.get(a, 0xffffffff))
        masks.extend(bits.to_bytes(16, "little"))
    return masks, routes


def exercise(tool, base, rounds, depth):
    nonlocal_count = [0, 0]
    path = base/"图 φ.bin"

    def run(*args, code=0):
        p = subprocess.run([tool, *args], cwd=base, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=600)
        require(p.returncode == code and not (p.stderr if code == 0 else p.stdout),
                (args[:3], p.returncode, code, p.stdout[:80], p.stderr[:160]))
        nonlocal_count[bool(code)] += 1
        return p.stdout

    def verify(v, s, all_axes=True):
        raw = make(v, s)
        path.write_bytes(raw)
        masks, routes = oracle(v, s)
        g = Graph(raw)
        require(run("--masks", path) == masks, "SCC or mask mismatch")
        require(run("--digest", path) == sha256(masks).hexdigest().encode()+b"\n", "digest")
        expected = [b"id\tmodule\ttheorem\taxioms\n"]
        for i, (j, label, _) in enumerate(s):
            used = [v[x][1] for x in routes if routes[x][len(v)+i] != 0xffffffff]
            expected.append(f"{i}\t{label}\t{v[j][1]}\t{','.join(used)}\n".encode())
        require(run("--table", path) == b"".join(expected), "table")
        for a, hops in routes.items():
            if not all_axes and a not in (0, 1, 63, 64, 65, 126, 127):
                continue
            raw = run("--routes", v[a][1], path)
            require(raw == struct.pack("<%dI" % len(hops), *hops), (a, hops[:4]))
            g.check(v[a][1], raw, masks)
        return expected

    run("--help")
    for args in [[], ["--bogus"], ["--table"], ["--help", "file"], ["--find", "", path],
                 ["--show", "-1", path], ["--show", "2a", path], ["--show", "2097152", path],
                 ["--routes", "", path], ["--path", "42", "a"]]:
        run(*args, code=2)
    run("--table", path, code=3)
    verify([("t", "empty", [])], [])
    run("--routes", "unknown", path, code=1)
    run("--show", "0", path, code=1)
    vertices = [("a", "A", []), ("a", "B", [0]), ("t", "φ.🧩", [3, 0]),
                ("i", "Ind", [4, 5]), ("c", "Ctor", [3, 1]), ("r", "Rec", [3, 1]),
                ("t", "Isolated", [6]), ("t", "Tie", [5, 4, 5])]
    rows = [(2, "Init.One", [3, 0]), (2, "Other", [6]), (7, "Init.Two", [5, 4, 5])]
    expect = verify(vertices, rows)
    require(run("--show", "1", path) == expect[0]+expect[2], "distinct row")
    require(run("--find", "φ.🧩", path) == b"".join(expect[:3]), "UTF-8")
    require(run("--find", "Init.", path) == expect[0]+expect[1]+expect[3], "module search")
    require(run("--path", "2", "B", path) == expect[0]+expect[3]+
            b"step\tvertex\tkind\tdeclaration\n0\t10\ts\tTie\n1\t5\tr\tRec\n2\t1\ta\tB\n",
            "equal length tie")
    run("--find", "absent", path, code=1)
    run("--path", "1", "A", path, code=1)
    run("--path", "1", "unknown", path, code=1)
    # The graph packer may share identical lists, but must ignore reference answers.
    (base/"Vertices.tsv").write_bytes(b"0\ta\tA\t\t0\n1\tt\tP\t0\t0\n")
    (base/"Statements.tsv").write_bytes(b"Mine\t1\tP\t0\tA\nOther\t1\tP\t\t\n")
    original = base/"first.bin"
    export(base, original)
    (base/"Vertices.tsv").write_bytes(b"0\ta\tA\t\tx\n1\tt\tP\t0\t\n")
    (base/"Statements.tsv").write_bytes(b"Mine\t1\tP\t0\t\nOther\t1\tP\t\tFAKE\n")
    other = base/"second.bin"
    export(base, other)
    require(original.read_bytes() == other.read_bytes(), "oracle leaked into graph")
    require(run("--table", other).endswith(b"0\tMine\tP\tA\n1\tOther\tP\t\n"), "shared ranges")
    rng = Random(139)
    for count in range(rounds):
        n = 8+rng.randrange(85)
        a = rng.randrange(min(n-2, 9))
        v = [("a" if j < a else "t", str(j), [rng.randrange(n) for _ in range(rng.randrange(6))])
             for j in range(n)]
        s = [(rng.randrange(a, n), "M"+str(j), [rng.randrange(n) for _ in range(rng.randrange(5))])
             for j in range(4)]
        verify(v, s)
    wide = [("a", "Axis"+str(i), []) for i in range(128)]+[("t", "T", list(range(128)))]
    verify(wide, [(128, "M", list(range(128)))], False)
    very_long = [("a", str(i).rjust(4095, "X"), []) for i in range(128)]+[("t", "T"*4095, [])]
    verify(very_long, [(128, "M"*4095, list(range(128)))]*4, False)
    # Long chain with a closing edge, one SCC and a single outgoing edge.
    v = [("a", "A", [])]+[("t", "T"+str(i), [i+1]) for i in range(1, depth)]
    v.append(("t", "Last", [1, 0]))
    path.write_bytes(make(v, [(1, "M", [1])]))
    require(run("--masks", path) == (b"\1"+b"\0"*15)*(depth+2), "deep SCC")
    data = run("--path", "0", "A", path)
    require(data.count(b"\n") == depth+5 and data.endswith(b"\t0\ta\tA\n"), "deep path")
    print("PASS", rounds, "seeded graphs, cycle length", depth, "128-bit sets and UTF-8")

    broken = make([("a", "A", []), ("t", "P", [0])], [(1, "M", [0])])
    refuse = [(4, broken[:n]) for n in {0, 2, 12, 23, 24, 56, len(broken)-1}]
    refuse.extend([(4, broken+b"\0"), (4, b"."+broken[1:])])
    for pos, val, code in [(8, 0, 4), (8, 2097153, 5), (12, 2097152, 5),
                           (12, 0xffffffff, 5), (16, 67108865, 5), (20, 134217729, 5),
                           (24, 1, 4), (28, 3, 4), (32, 1, 4), (36, 0x161, 4),
                           (36, 0, 4), (40, 1, 4), (44, 5, 4), (48, 0, 4),
                           (56, 0, 4), (60, 0, 4), (64, 1, 4), (68, 0, 4),
                           (68, 2, 4), (72, 2, 4), (76, 0xffffffff, 4)]:
        bad = bytearray(broken)
        struct.pack_into("<I", bad, pos, val)
        refuse.append((code, bad))
    for label in [b"", b"\t", b"\n", b"\x01", b"\x7f", b"\xff", b"\xc0\x80", b"\xc4",
                  b"\xe0\x80\x81", b"\xed\xa0\x80", b"\xf0\x81\x81\x81", b"\xf4\x90\x90\x90",
                  b"\xe3\x82", b"\xc3X", b"\0B", b"\xf5\x80\x80\x80"]:
        bad = bytearray(broken[:-2]+label+b"\0")
        struct.pack_into("<I", bad, 20, 5+len(label))
        refuse.append((4, bad))
    refuse.extend([(4, make([("a", "A", []), ("a", "A", [])], [])),
                   (4, make([("a", "A,B", [])], [])),
                   (5, make(wide+[("a", "Extra", [])], [])),
                   (5, make([("o", "m"*4096, [])], []))])
    for code, payload in refuse:
        path.write_bytes(payload)
        run("--masks", path, code=code)
    print("PASS", len(refuse), "malformed/oversized graphs,", nonlocal_count[0],
          "valid commands and", nonlocal_count[1], "expected nonzero exits")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tool", type=Path)
    p.add_argument("--scratch", required=True, type=Path)
    p.add_argument("--rounds", type=int, default=32)
    p.add_argument("--depth", type=int, default=100000)
    args = p.parse_args()
    with tempfile.TemporaryDirectory(dir=args.scratch) as d:
        exercise(args.tool.resolve(strict=True), Path(d).resolve(), args.rounds, args.depth)
