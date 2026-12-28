#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the native v5 stream against the separate on-disk library path."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory

from library_check import sample
from proofs import simple, require


def number(n):
    return struct.pack("<Q", n)


def header(roots, count):
    return b"L4LIBV01"+number(roots)+number(count)


def entry(name, parts):
    return (number(len(name))+number(len(parts))+name
            + b"".join(number(len(data))+data for data in parts))


def verify(exe, work, limited=None):
    folder = work/"模块 graphs"
    folder.mkdir()
    sample(folder, "Source", proofs=[("identity", True)])
    sample(folder, "Left", ["Source"])
    sample(folder, "Right", ["Source"])
    sample(folder, "Top", ["Left", "Right"], [("direct", "identity")])
    sample(folder, "Other", proofs=[("distinct", True)])
    sample(folder, "Wrong", proofs=[("bad", False)])
    sample(folder, "Missing", ["NotThere"])
    sample(folder, "Ambiguous", ["Source", "Alias"], [("uses", "identity")])
    sample(folder, "Alias", proofs=[("identity", True)])
    sample(folder, "CycleA", ["CycleB"])
    sample(folder, "CycleB", ["CycleA"])
    sample(folder, "汉字", proofs=[("unicode", True)])
    simple(folder)
    env = dict(os.environ, HOME=str(work), PATH="", LEAN_PATH=str(folder),
               ELAN_HOME=str(work/"absent"))
    isolated = dict(env, LEAN_PATH=str(work/"unavailable"))
    calls = errors = 0

    def run(args, payload, expect, *, use=env, checker=exe):
        nonlocal calls, errors
        p = subprocess.run([checker, *args], cwd=work, env=use, input=payload,
                           capture_output=True, timeout=360)
        calls += 1
        require(p.returncode == expect and bool(p.stderr) == (expect == 2),
                calls, args, expect, p.returncode, p.stdout[:125], p.stderr[:170])
        if expect == 2:
            errors += 1
            require(not p.stdout, "partial output before input validation", calls)
        return p.stdout

    def parts(name):
        path = folder/(name+".olean")
        files = [path]
        if name == "Split":
            files.extend([Path(str(path)+ext) for ext in (".server", ".private")])
        return [p.read_bytes() for p in files]

    def record(name):
        return entry(name.encode(), parts(name))

    def packet(n, *keys):
        return header(n, len(keys))+b"".join(map(record, keys))

    def request(keys):
        return b"".join(s.encode()+b"\0" for s in keys)

    pack = ["--pack-library", "--lean-path"]
    replay = ["--packed-library"]
    original = ["--library", "--lean-path"]

    def pair(roots, order, status):
        data = request(roots)
        blob = run(pack, data, 0)
        require(blob == packet(len(roots), *order), "unexpected format or part contents", roots)
        for options in ([], ["--explain"]):
            live = run(options+original, data, status)
            buffered = run(options+replay, blob, status, use=isolated)
            require(live == buffered, roots, "stream result differs from ordinary library mode")
        return blob

    # Dependency order is first discovery, with requested roots first.
    names = ["Top", "Left", "Right", "Source"]
    top = pair(["Top"], names, 0)
    pair(["Top", "Source"], ["Top", "Source", "Left", "Right"], 0)
    pair(["Wrong", "Source"], ["Wrong", "Source"], 1)
    pair(["汉字"], ["汉字"], 0)
    pair(["Ambiguous"], ["Ambiguous", "Source", "Alias"], 1)
    split = pair(["Split"], ["Split"], 0)
    both = pair(["Top", "Split"], ["Top", "Split", "Left", "Right", "Source"], 0)
    # Import order after the requested prefix need not be canonical on input.
    desired = run(original, b"Top\0", 0)
    require(run(replay, packet(1, "Top", "Source", "Right", "Left"), 0) == desired,
            "import order changed a theorem")

    def refuse(blob, **kw):
        run(replay, blob, 2, **kw)

    for data in (b"", b"Source", b"\0", b"Top\0Source\0Top\0", b"A/B\0", b"A=B\0",
                 b"Top\0Missing\0", b"CycleA\0", b"NotThere\0"):
        run(pack, data, 2)
    run(["--explain", *pack], b"Source\0", 2)
    run(pack, b"Source\0", 2, use=isolated)
    run(["--packed-library", "--lean-path"], top, 2)
    # Include valid local files on purpose. A missing import must not fall
    # back to them, even when the environment points straight at their copies.
    for data in (packet(1, "Left"), packet(1, "Top", "Left", "Right"),
                 packet(1, "Top", "Left", "Right", "Source", "Other"),
                 packet(1, "CycleA", "CycleB"), packet(2, "Source", "Source"),
                 packet(1, "Source", "Source"), packet(1, "Missing")):
        refuse(data)
    for n in (0, 1, 7, 8, 15, 16, 23, 24, 31, 32, 39, 40, 42, 43, 48, 51, 53, 128,
              len(top)//2, len(top)-1):
        refuse(top[:n])
    for blob in (top+b"\0", b"L4LIBV00"+top[8:], top+top, split[:-1],
                 header(0, 1)+record("Source"), header(2, 1)+record("Source"),
                 header(1, 16385), header((1<<64)-1, 1), header(1, 0)):
        refuse(blob)
    single = header(1, 1)
    data, = parts("Source")
    for name in (b"", b"bad/name", b"bad\\name", b"bad=name", b".x", b"bad..x", b"bad.",
                 b"nul\0tail", b" ", b"..", b"C:drive", b"a"*249, b"\x80", b"\xc0\x80",
                 b"\xed\xa0\x80", b"\xf4\x90\x80\x80", b"\xe2\x82"):
        refuse(single + entry(name, [data]))
    for n in (0, 2, 4, (1<<64)-1):
        refuse(single+number(6)+number(n)+b"Source"+number(len(data))+data)
    for n in (0, 104, 113, 268435464, (1<<64)-1):
        refuse(single+number(6)+number(1)+b"Source"+number(n)+data)
    refuse(single+entry(b"Split", parts("Split")[:1]))
    refuse(single+entry(b"Split", list(reversed(parts("Split")))))
    refuse(single+entry(b"Source", [data]*3))
    refuse(single+entry(b"X", [b"bad"+data[3:]]))
    refuse(single+number((1<<64)-1)+number(1))
    if limited is not None:
        # The optional test binary has PACK_MAX_BYTES set to len(Source).
        # The one-part packet fits exactly. Two payloads exceed the budget.
        one = packet(1, "Source")
        normal = run(original, b"Source\0", 0)
        require(run(replay, one, 0, checker=limited) == normal, "limit equality")
        require(run(pack, b"Source\0", 0, checker=limited) == one, "limit writer equality")
        refuse(packet(2, "Source", "Other"), checker=limited)
        run(pack, b"Source\0Other\0", 2, checker=limited)

    # Check all 64-bit lanes of a nontrivial closure, with an import in word 2.
    chain = [f"M{i:03}" for i in range(71)]
    for i, name in enumerate(chain):
        sample(folder, name, chain[i+1:i+2], [("last", True)] if i == 70 else [])
    chain_data = packet(1, *chain)
    require(run(replay, chain_data, 1) == run(original, request(chain[:1]), 1),
            "transitive closure across words")
    refuse(packet(1, *chain, "Other"))
    require(run(replay, packet(2, "Other", *chain), 0) ==
            run(original, request(["Other", chain[0]]), 0), "union of two closures")
    # Feed the true split module and its import graph a few bytes at a time.
    with subprocess.Popen([exe, *replay], cwd=work, env=isolated, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0) as p:
        view = memoryview(both)
        while view:
            count = p.stdin.write(view[:13])
            require(count and count > 0, "short pipe write")
            view = view[count:]
        p.stdin.close()
        p.stdin = None
        out, err = p.communicate(timeout=360)
        require(p.returncode == 0 and not err and
                out == run(original, request(["Top", "Split"]), 0), "fragmented pipe", err)
        calls += 1
    if os.name == "posix" and Path("/dev/full").exists():
        with open("/dev/full", "wb") as sink:
            p = subprocess.run([exe, *pack], env=env, cwd=work, stdout=sink,
                               input=b"Top\0", stderr=subprocess.PIPE, timeout=360)
        require(p.returncode == 2 and b"output error" in p.stderr, "output error")
    print(f"v5 packed library: {calls} commands, {errors} input errors, "
          f"one-part {len(data)} bytes, diamond {sha256(top).hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checker", type=Path)
    parser.add_argument("--limited", type=Path, help="optional test build with smaller byte limit")
    parser.add_argument("--scratch", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(dir=args.scratch) as temp:
        verify(args.checker.resolve(strict=True), Path(temp).resolve(),
               args.limited.resolve(strict=True) if args.limited else None)
