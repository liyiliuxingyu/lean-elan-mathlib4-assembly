#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare the standalone driver to the complete Lean table and independent long traces."""
import argparse
from hashlib import sha256
from itertools import groupby, product
from pathlib import Path
import random
import subprocess

PIN = "12b0e4ada3c6a57070412adc1887f63bbb5c64f266fd5d60fe64369a2ecc9f74"


def check(value, *detail):
    if not value:
        raise ValueError(detail)


def run(exe, *args, rc=0):
    r = subprocess.run([exe, *args], stdin=subprocess.DEVNULL, capture_output=True, timeout=90)
    check(r.returncode == rc, rc, r.returncode, str(args)[:64])
    if rc == 0:
        check(not r.stderr, r.stderr[:128])
    else:
        check(not r.stdout and b"Usage: signs" in r.stderr, "invalid input")
    return r.stdout


def value(sequence):
    kept = sequence.replace("0", "")
    compressed = "".join(k for k, _ in groupby(kept))
    return max(len(compressed)-1, 0), kept, compressed


def verify(exe, data):
    check(sha256(data).hexdigest() == PIN, "wrong oracle")
    check(b"PASS - 6561 sequences" in run(exe), "self-test")
    rows = run(exe, "--all")
    check(rows == data, "Lean comparison")
    for seq, row in zip(product("0-+", repeat=8), rows.splitlines(), strict=True):
        s = "".join(seq)
        check(row == f"{s} {value(s)[0]}".encode(), "table", s)
    fixed = ["", "+0-++-", "000", "0", "-", "--", "++", "-+", "++--", "--+--", "-0-0+00-",
             "+-"*2048, "0"*4096, "+"*4096, "+"+"0"*4094+"-", "-"+"0"*4094+"-"]
    rng = random.Random(127)
    for n in (7, 8, 9, 13, 14, 15, 63, 64, 65, 255, 256, 257, 511, 1023, 2048, 4095):
        fixed.append("".join(rng.choice("-+0") for _ in range(n)))
    for s in fixed:
        count, kept, compressed = value(s)
        expected = f"input    {s}\nnonzero  {kept}\nruns     {compressed}\nchanges  {count}\n"
        check(run(exe, s) == f"{count}\n".encode(), len(s), "number")
        check(run(exe, "--trace", s) == expected.encode(), len(s), "trace")
    bad = [("a",), ("--trace",), ("+", "-"), ("--trace", "0", "+"), ("0-", "0", "0"),
           ("++ 0",), ("001",), ("--ALL",), ("0"*4097,), ("--trace", "+"*4097,), ("＋0",)]
    for args in bad:
        run(exe, *args, rc=2)
    print(f"PASS - 6561 oracle rows, {len(fixed)} values and traces, {len(bad)} invalid inputs")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("program", type=Path)
    p.add_argument("table", type=Path)
    a = p.parse_args()
    verify(a.program.resolve(strict=True), a.table.read_bytes())
