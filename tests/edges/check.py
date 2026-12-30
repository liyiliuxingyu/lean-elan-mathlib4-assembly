#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test the directory reader against the pinned Lean 4.39 private imports."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
PINS = json.loads((ROOT/"Expected.json").read_bytes())
REFERENCE = "3f439b3c5511a15bce5c61893c5bc05647bb5566d8fc4bb47d39b27788cef880"
PARTS = (".olean", ".olean.server", ".olean.private")


def require(ok, details):
    if not ok:
        raise ValueError(details)


def digest(b):
    return sha256(b).hexdigest()


def check_group(tool, solver, lib, group, target, ref):
    row = PINS[group]
    names = row["imports"]
    order = tool("--modules", lib, *names)
    require(len(order.splitlines()) == row["modules"] and digest(order) == row["order"], group)
    data = tool("--graph", lib, *names)
    require(data[:8] == b"L4AX01\r\n" and digest(data) == row["graph"], group)
    require(list(struct.unpack_from("<4I", data, 8)) == row["counts"], group)
    if ref:
        require(data == (ref/(group+".bin")).read_bytes(), group)
    out = target/(group+".bin")
    with out.open("xb") as f:
        f.write(data)
    require(solver("--digest", out) == (row["masks"]+"\n").encode(), group)
    print("PASS", group, row["modules"], *row["counts"], row["graph"], flush=True)


class Run:
    def __init__(self, executable):
        self.path = executable.resolve(strict=True)
        self.ok = self.bad = 0

    def __call__(self, *args, rc=0, reason=b""):
        p = subprocess.run([self.path, *args], stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=1200 if not rc else 60)
        detail = (args, p.returncode, p.stderr[:500], len(p.stdout))
        require(p.returncode == rc, detail)
        if rc:
            require(not p.stdout and p.stderr and reason in p.stderr, detail)
            self.bad += 1
        else:
            require(not p.stderr, detail)
            self.ok += 1
        return p.stdout


def read_parts(lib, name):
    return [(lib/"Init"/(name+s)).read_bytes() for s in PARTS]


def test_errors(tool, lib, tmp):
    # All edits happen in the temporary directory. The real inputs are read-only.
    p = lib/"Init/Prelude.olean"
    tool(rc=2)
    tool("--help", "extra", rc=2)
    tool("--unknown", lib, "Init", rc=2)
    tool("--graph", "", "Init", rc=2)
    tool("--modules", lib, rc=2)
    tool("--refs", p, rc=2)
    tool("--refs", p, "Nat", "extra", rc=2)
    tool("--refs", p, "", rc=2)
    tool("--refs", p, "Nat.missing", rc=1, reason=b"No matching")
    tool("--refs", tmp/"missing.olean", "x", rc=2, reason=b"Cannot read")
    for name in ("", ".", ".A", "A.", "1A", "Init.0", "Init..Core", "Init/Prelude",
                 "Init\\Prelude", "..", "A:B", "A#0", "-bad", "bad name", "B"*240):
        tool("--graph", lib, name, rc=2, reason=b"Unsupported module")
    x = tmp/"private test"
    x.mkdir()
    init = x/"Init"
    init.mkdir()
    pre = read_parts(lib, "Prelude")
    coe = read_parts(lib, "Coe")
    for part, data in zip(PARTS, pre):
        (init/("Prelude"+part)).write_bytes(data)
    for part, data in zip(PARTS, coe):
        (x/("NoImports"+part)).write_bytes(data)
    # Redirect only the copy's import array to the empty case.
    q = lambda b, at: struct.unpack_from("<Q", b, at)[0]
    head = bytearray(coe[0])
    root = q(head, 96)-q(head, 80)
    imports = q(head, root+8)-q(head, 80)
    require(q(head, imports+8) == 2, "Init.Coe pinned import count")
    struct.pack_into("<Q", head, imports+8, 0)
    (x/"NoImports.olean").write_bytes(head)
    tool("--graph", x, "NoImports", rc=2, reason=b"Unresolved constant")
    (init/"Prelude.olean").write_bytes(coe[0])
    tool("--modules", x, "Init.Prelude", rc=2, reason=b"Cycle")
    (init/"Prelude.olean").write_bytes(pre[0])
    tool("--graph", x, "Init.Prelude", "Init.Unknown", rc=2, reason=b"Cannot read")
    for i, (part, data) in enumerate(zip(PARTS, pre)):
        (x/("Copy"+part)).write_bytes(data)
        if i != 2:
            tool("--graph", x, "Copy", rc=2, reason=b"Cannot read")
    tool("--graph", x, "Init.Prelude", "Copy", rc=2, reason=b"duplicate")
    require(tool("--modules", x, "Copy", "Copy") == b"Copy\n", "deduplicate roots")
    require(tool("--graph", x, "Copy", "Copy") == tool("--graph", x, "Copy"), "one module")
    for i, block in enumerate(pre):
        path = x/("Copy"+PARTS[i])
        for bad in (b"", block[:104], block[:-1], block[:-8],
                    b"BAD!!!"+block[6:], block[:39]+b"!"+block[40:],
                    block[:80]+bytes(8)+block[88:], block[:96]+bytes(8)+block[104:]):
            path.write_bytes(bad)
            tool("--graph", x, "Copy", rc=2, reason=b"Malformed")
        path.write_bytes(block)
    bases = [q(b, 80) for b in pre]

    def pos(a):
        i = max(j for j in range(3) if a >= bases[j])
        return i, a-bases[i]

    def u(a):
        i, at = pos(a)
        return q(pre[i], at)

    def reject(a, value, width=8):
        i, at = pos(a)
        b = bytearray(pre[i])
        b[at:at+width] = value.to_bytes(width, "little")
        path = x/("Copy"+PARTS[i])
        path.write_bytes(b)
        tool("--graph", x, "Copy", rc=2)
        path.write_bytes(pre[i])

    root = q(pre[2], 96)
    arr = u(root+24)
    first = u(arr+24)
    payload = u(first+8)
    const = u(payload+8)
    name = u(const+8)
    typ = u(const+24)
    require((u(first) >> 56, u(typ) >> 56) == (1, 7), "first definition")
    reject(root+24, arr+1)
    reject(arr+8, u(arr+8)+1)
    reject(arr+24, first+1)
    reject(first+7, 9, 1)
    reject(payload+4, 7, 2)
    reject(payload+16, 1)
    reject(const+8, 1)
    reject(const+24, bases[1]-8)
    reject(name+8, name)
    reject(typ+7, 12, 1)
    reject(typ+16, typ)
    reject(typ+24, typ)
    for tag in (2, 3, 5):
        val = next(u(ptr+8) for i in range(u(arr+8))
                   if u(ptr := u(arr+24+i*8)) >> 56 == tag)
        if tag == 5:
            ctor = u(val+40)
            if ctor != 1:
                reject(ctor+16, ctor)
                reject(ctor+8, 0)
            reject(val+40, val)
        else:
            reject(val+16, 3)
    require(tool("--refs", x/"Copy.olean", "Nat").endswith(b"constructor\tNat.succ\n"), "restore")


def check_typed(tool, lib, path):
    data = path.read_bytes().replace(b"\r\n", b"\n")
    require(digest(data) == REFERENCE, "Run Refs.lean against the pinned toolchain")
    rows = data.split(b"@\t")[1:]
    require(len(rows) == 4504, "expected 4504 declarations")
    for item in rows:
        mod, expected = item.split(b"\n", 1)
        name = expected.splitlines()[1].split(b"\t")[1].decode()
        p = lib/(mod.decode().replace(".", "/")+".olean")
        require(tool("--refs", p, name) == expected, (p, name))
    print("PASS - 4504 declarations compared with Refs.lean", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("edges", "axioms", "lib"):
        p.add_argument("--"+k, type=Path, required=True)
    p.add_argument("--all", action="store_true", help="include six large imports")
    p.add_argument("--typed", type=Path, help="compare each declaration with Refs.lean stdout")
    p.add_argument("--graphs", type=Path, help="also compare actual files from axiom_graph.py")
    p.add_argument("--scratch", type=Path, help="existing temporary directory")
    a = p.parse_args()
    reader, solver = Run(a.edges), Run(a.axioms)
    lib = a.lib.resolve(strict=True)
    with tempfile.TemporaryDirectory(dir=a.scratch) as d:
        require(b"--refs" in reader("--help"), "help")
        test_errors(reader, lib, Path(d))
        for group in (PINS if a.all else ("Init",)):
            check_group(reader, solver, lib, group, Path(d), a.graphs)
        if a.typed:
            check_typed(reader, lib, a.typed)
    print("PASS", reader.ok+solver.ok, "successful commands,", reader.bad, "expected refusals")
