#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify actual static links, a controlled swap and format errors."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import struct

from check_scalar import call, require

GROUPS = ["Upper", "Lower", "Alpha", "Digit", "Alphanum", "ToChar"]
WIN = os.name == "nt"


def malformed(data, offsets):
    for k in (0, 1, 40, len(data)//2, len(data)-1):
        yield data[:k]
    yield data+b"\0"
    for k in offsets:
        x = bytearray(data)
        x[k] ^= 0x80
        yield x


def vectors():
    for n in range(256):
        u = int(65 <= n <= 90)
        l = int(97 <= n <= 122)
        d = int(48 <= n <= 57)
        yield f"{n} {u} {l} {u|l} {d} {u|l|d} {n}\n".encode()


def driver_errors(b):
    if WIN:
        yield from malformed(b, [0, 2, 8, 12, 16, 20, 36, 40, 56])
    else:
        off = struct.unpack_from("<Q", b, 40)[0]
        rel, = [struct.unpack_from("<Q", b, h+24)[0] for h in range(off, len(b), 64)
                if struct.unpack_from("<I", b, h+4)[0] == 4]
        yield from malformed(b, [0, 4, 5, 16, 18, 24, 32, 40, 52, 60, 62, off,
                                 rel+7, rel+8, rel+15, rel+23, rel+24+16])
        x = bytearray(b)
        x[rel+24:rel+32] = x[rel:rel+8]
        yield bytes(x)


def exercise(linker, entry, objects, gnu, out):
    out.mkdir()
    def run(*args, **kw):
        return call(*args, cwd=out, **kw)

    def command(dst, inputs, driver=entry, pin=None):
        if WIN:
            flags = ["--entry"] if pin is None else ["--expect", pin]
            return [linker, *flags, "win_start", dst, driver,
                    *(s for name, obj in inputs for s in ("--group", name, obj, "--end"))]
        return [linker, dst, driver, *(s for pair in inputs for s in pair)]

    units = [(k, objects/(k+".o")) for k in GROUPS]
    original = {p: p.read_bytes() for p in [entry, gnu, *(p for _, p in units)]}
    result = out/"Byte-Table.exe"
    pin = sha256(original[gnu]).hexdigest()
    run(*command(result, units, pin=pin))
    require(result.read_bytes() == original[gnu], "complete GNU executable")
    run(*command(result, units), rc=1)
    require(result.read_bytes() == original[gnu], "do not replace")
    rows = list(vectors())
    require(run(result) == b"".join(rows), "all rows")
    for n, row in enumerate(rows):
        require(run(result, str(n)) == row, "single row", n)
    require(run(result, "003") == rows[3], "leading zeros")
    for args in [("",), ("256",), ("999",), ("1234",), (" 1",), ("+4",),
                 ("1", "2"), ("-255",), ("７",), ("0x11",), ("1x",)]:
        run(result, *args, rc=2)

    # Swapping just two source objects must change the first two columns.
    swap = out/"Swapped.exe"
    changed = [(GROUPS[0], units[1][1]), (GROUPS[1], units[0][1]), *units[2:]]
    run(*command(swap, changed))
    require(swap.read_bytes() != result.read_bytes(), "different inputs")
    swapped = []
    for row in rows:
        cols = row.split()
        cols[1], cols[2] = cols[2], cols[1]
        swapped.append(b" ".join(cols)+b"\n")
    require(run(swap) == b"".join(swapped), "swapped rows")

    bad = out/"Rejected.exe"
    failures = 0
    def reject(*args):
        nonlocal failures
        run(*args, rc=1)
        require(not bad.exists(), "partial output", args)
        failures += 1

    reject(*command(bad, units[:-1]))
    reject(*command(bad, [units[0], *units]))
    reject(*command(bad, [("Wrong", units[0][1]), *units[1:]]))
    reject(*command(bad, [("Bad-character", units[0][1]), *units[1:]]))
    reject(*command(bad, [("a"*16, units[0][1]), *units[1:]]))
    reject(*command(bad, units, out/"missing"))
    if WIN:
        reject(*command(bad, changed, pin=pin))
        reject(linker, "--entry", "win_start", bad, entry, *(p for _, p in units))
    else:
        reject(*command(bad, [*units, ("Unused", units[0][1])]))
        reject(*command(bad, units, out))
    damaged = out/"Damaged.o"
    for data in driver_errors(original[entry]):
        damaged.write_bytes(data)
        reject(*command(bad, units, damaged))
    obj = original[units[0][1]]
    offsets = ([0, 2, 4, 8, 12, 16, 18, 20, 36, 40, 56, 76, 80, 116, 120, 124,
                132, -126, -114, -110, -106, -102, -92, -82, -72, -42, -28, -15, -1] if WIN else
               [0, 4, 16, 18, 40, 60, 160, 168, 472, 480, 488, 497, 558])
    for data in malformed(obj, offsets):
        damaged.write_bytes(data)
        reject(*command(bad, [(units[0][0], damaged), *units[1:]]))
    for p, data in original.items():
        require(data == p.read_bytes(), p)
    print("PASS - exact GNU link", pin, "256 rows, swap, 11 invalid calls,", failures, "link refusals")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("linker", "driver", "objects", "reference"):
        p.add_argument(k, type=Path)
    p.add_argument("--out", required=True, type=Path, help="new folder")
    a = p.parse_args()
    exercise(a.linker.resolve(strict=True), a.driver.resolve(strict=True),
             a.objects.resolve(strict=True), a.reference.resolve(strict=True), a.out.absolute())
