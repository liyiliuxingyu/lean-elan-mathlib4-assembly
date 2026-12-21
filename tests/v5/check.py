#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Read-only v5 metadata tests. Modified images are never given to upstream Lean."""
import argparse
import os
from pathlib import Path
import struct
import subprocess
import tempfile
from expressions import graphs


class Part:
    """Minimal metadata layout for the assembly reader, not a loadable Lean environment."""
    def __init__(self, index):
        self.base = 0x2468000000 + (index << 16)
        self.data = bytearray(104)
        self.data[:7] = b"olean\x05\0"
        version = b"4.39.0-nightly-2026-12-19"
        self.data[7:7+len(version)] = version
        self.data[40:80] = b"d633083e56e123dccdbeb6ca4e392fa47ad54e5a"

    def put(self, tag, fields=(), rest=b"", size=None):
        here = self.base + len(self.data)
        self.data += struct.pack("<IHBB", 0, size or (8 + len(fields)*8 + len(rest)), len(fields), tag)
        self.data += struct.pack("<" + "Q"*len(fields), *fields) + rest
        self.data += b"\0" * (-len(self.data) % 8)
        return here

    def array(self, *values):
        return self.put(246, (), struct.pack("<QQ" + "Q"*len(values), len(values), len(values), *values), 1)

    def name(self, text, prefix=1):
        b = text.encode() + b"\0"
        string = self.put(249, (), struct.pack("<QQQ", len(b), len(b), len(text)) + b, 1)
        return self.put(1, (prefix, string), b"\0"*8)

    def module(self, names, constants, empty, split=True):
        return self.put(0, (empty, names, constants, empty, empty, 1, 1), bytes([split]))

    def finish(self, root):
        self.data += b"\0"*8
        struct.pack_into("<QQQ", self.data, 80, self.base, len(self.data)-104, root)
        return bytes(self.data)


def exercise(exe, folder, fixtures):
    def run(*args, status=0, data=b""):
        p = subprocess.run([exe, *args], input=data, capture_output=True, timeout=120)
        if p.returncode != status or (status == 2 and not p.stderr) or (status != 2 and p.stderr):
            raise AssertionError((args, status, p.returncode, p.stdout[:170], p.stderr[:170]))
        return p.stdout

    def expect(output, value):
        if output != value:
            raise AssertionError((len(output), output[:160], len(value), value[:160]))

    a, b, c = (Part(i) for i in range(3))
    empty = a.array()
    main = a.name("Test")
    name = a.name("x.y", main)
    ty = a.put(3, (1,), bytes(8))
    val = a.put(0, (name, 1, ty))
    axiom = a.put(0, (a.put(0, (val,), b"\0"),))
    names = a.array(name)
    constants = a.array(axiom)
    public = a.module(names, constants, empty)
    # A server region can share the entire public root. Its string and
    # numeric nodes here are referenced only from the third part.
    tag = b.name("字#%\n", main)
    special = b.put(2, (tag, 15), bytes(8))
    proof = c.put(3, (1,), bytes(8))
    theorem = c.put(2, (c.put(0, (val, proof, 1)),))
    extra = c.put(0, (special, 1, ty))
    decl = c.put(0, (c.put(0, (extra,), b"\0"),))
    pnames = c.array(name, special)
    pconstants = c.array(theorem, decl)
    private = c.module(pnames, pconstants, empty)
    blobs = [a.finish(public), b.finish(public), c.finish(private)]
    paths = [folder / ("模块 examples.olean" + suf) for suf in ("", ".server", ".private")]
    path = paths[0]
    paths[0].write_bytes(blobs[0])
    pub = b"stored-axiom\tTest.x%2Ey\n"
    thm = b"stored-theorem\tTest.x%2Ey\n"
    other = "stored-axiom\tTest.字%23%25%0A.#7\n".encode()
    expect(run("--public", "--list", path), pub)
    run(path, status=2)
    paths[1].write_bytes(blobs[1])
    run(path, status=2)
    paths[2].write_bytes(blobs[2])
    expect(run("--list", path), thm + other)
    expect(run(path, "Test.字%23%25%0A.#7", "Test.x%2Ey", "missing", status=1),
           other + thm + b"missing\tmissing\n")
    want = f"\tpublic+{ty-a.base}\tprivate+{proof-c.base}\n".encode()
    expect(run("--roots", path, "Test.x%2Ey"), thm[:-1] + want)
    expect(run("--expr", path, "Test.x%2Ey"), thm[:-1] + b"\t1\t0\t1\t0\n")
    expect(run("--public", "--roots", path, "Test.x%2Ey"),
           pub[:-1] + f"\tpublic+{ty-a.base}\t-\n".encode())
    record = b"module\t3\t0\t2\t1\t0\t1\t0\t0\t0\t0\t0\n"
    file = str(path).encode() + b"\0"
    expect(run("--batch", data=file), record)
    count = max(2, 66000 // len(file) + 1)
    expect(run("--batch-list", data=file*count), (thm + other + record)*count)
    expect(run("--batch"), b"")
    for data in (b"\0", file[:-1]):
        run("--batch", data=data, status=2)
    for args in ([], ["--public"], ["--list"], ["--batch", path], [path, ""],
                 [path, "not\ta\tname"], ["--list", path, "Test"], ["--bad-option"]):
        run(*args, status=2)
    if os.name == "posix" and Path("/dev/full").exists():
        with open("/dev/full", "wb") as out:
            p = subprocess.run([exe, "--list", path], stdout=out, stderr=subprocess.PIPE, timeout=45)
            if p.returncode != 2 or not p.stderr:
                raise AssertionError("undetected write error")

    def ptr(n):
        return struct.pack("<Q", n)

    changes = []
    for i in range(3):
        changes += [(i, 5, b"\x02"), (i, 6, b"\x01"), (i, 40, b"?"),
                    (i, 80, ptr(0)), (i, 88, ptr(len(blobs[i]))), (i, 96, ptr(1))]
    changes += [
        (1, 96, ptr(private)), (1, 80, ptr(c.base)), (2, 80, ptr(c.base+65536)),
        (2, 96, ptr(c.base+8)), (2, 96, ptr(c.base+119)), (2, 96, ptr(c.base+len(blobs[2]))),
        (0, public-a.base+6, b"\x06"), (0, public-a.base+64, b"\x02"),
        (2, private-c.base+8, ptr(names)), (2, private-c.base+64, b"\0"),
        (2, private-c.base+16, ptr(a.base+len(blobs[0])-16)),
        (2, private-c.base+16, ptr(b.base-64)), (2, private-c.base+24, ptr(names)),
        (2, pnames-c.base+8, ptr(1 << 62)), (2, pnames-c.base+32, ptr(name)),
        (2, pconstants-c.base+32, ptr(c.base+16)), (2, theorem-c.base+7, b"\x08"),
        (2, theorem-c.base+8, ptr(val)), (2, proof-c.base+7, b"\x0d"),
        (2, proof-c.base+4, b"\x28"), (0, ty-a.base+6, b"\x06"),
        (0, name-a.base+8, ptr(name)), (1, special-b.base+16, ptr(2)),
        (1, tag-b.base+16, ptr(c.base-16)), (1, 104+8, ptr(1 << 60)),
    ]
    for number, (i, off, raw) in enumerate(changes):
        bad = bytearray(blobs[i])
        if bad[off:off+len(raw)] == raw:
            raise AssertionError(("unchanged", number))
        bad[off:off+len(raw)] = raw
        paths[i].write_bytes(bad)
        expect(run("--list", path, status=2), b"")
        paths[i].write_bytes(blobs[i])
    for i in range(3):
        for n in (0, 103, len(blobs[i])-8):
            paths[i].write_bytes(blobs[i][:n])
            run(path, status=2)
        paths[i].write_bytes(blobs[i])
    # Single-part files must not acquire a private view by filename alone.
    solo = bytearray(blobs[0])
    solo[public-a.base+64] = 0
    path.write_bytes(solo)
    expect(run("--list", path), pub)
    print(f"v5 regions: {len(changes)+9} damaged inputs, {count} streamed modules, public/full lookups and roots")
    graphs(Part, run, expect, folder)
    if fixtures is not None:
        real = fixtures / "PartExample.olean"
        key = "AssemblyV5.flipEquality"
        expect(run("--public", real, key), b"stored-axiom\tAssemblyV5.flipEquality\n")
        expect(run(real, key), b"stored-theorem\tAssemblyV5.flipEquality\n")
        expect(run("--expr", real, key), b"stored-theorem\tAssemblyV5.flipEquality\t16\t0\t18\t0\n")
        expect(run("--public", "--expr", real, key), b"stored-axiom\tAssemblyV5.flipEquality\t16\t0\t-\t-\n")
        for tag, opt in (("public", ["--public"]), ("full", [])):
            data = str(real).encode() + b"\0"
            expect(run(*opt, "--batch-list", data=data),
                   (fixtures / (tag + ".tsv")).read_bytes().replace(b"\r\n", b"\n"))
        print("v5 parts: public and full declarations match the Lean 4.39 fixture")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reader", type=Path)
    parser.add_argument("--scratch", type=Path)
    parser.add_argument("--fixtures", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=args.scratch) as td:
        exercise(args.reader.resolve(), Path(td).resolve(), args.fixtures)
