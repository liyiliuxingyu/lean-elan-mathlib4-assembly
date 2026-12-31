#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exchange two existing string offsets. Leave caller and machine code untouched."""
from argparse import ArgumentParser
import json
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def swap(listing):
    lines = listing.splitlines(keepends=True)
    require(lines[0] in (b".typed64 COFF\n", b".typed64 ELF\n"), "typed member expected")
    rows = []
    windows = lines[0].endswith(b"COFF\n")
    token, position = (b".coffsym", 7) if windows else (b".elfsym", 2)
    for label in [b"lp_mathlib_Bool_xor3", b"lp_mathlib_Bool_carry"]:
        end = b"\t# "+label+b"\n"
        choices = [i for i, x in enumerate(lines) if x.endswith(end) and b"\t"+token+b" " in x]
        require(len(choices) == 1, label)
        line = choices[0]
        parts = lines[line][:-len(end)].split(b" ")
        require(len(parts) == (8 if windows else 9), "symbol row")
        require(parts[3] == (b"EXTERNAL" if windows else b"GLOBAL"), "definition")
        if windows:
            require(parts[position].startswith(b"@") and parts[2] == b"0001", "COFF name")
        else:
            require(parts[4] == b"FUNC" and parts[6] == b"0001", "ELF name")
        rows.append((line, parts, end))
    left, right = rows
    a, b = left[1][position], right[1][position]
    require(a != b, "different names")
    for target, other, key in [(left, right, b), (right, left, a)]:
        fields = target[1].copy()
        fields[position] = key
        lines[target[0]] = b" ".join(fields)+other[2]
    return b"".join(lines)


def difference(before, after):
    require(len(before) == len(after), "length")
    return [[i, a, b] for i, (a, b) in enumerate(zip(before, after)) if a != b]


def verify(first, second):
    if first[:2] == b"\x64\x86":
        expected = [[0x182, 4, 25], [0x194, 25, 4]]
    else:
        require(first[:4] == b"\x7fELF", "ELF")
        expected = [[0xc8, 1, 22], [0xe0, 22, 1]]
    require(difference(first, second) == expected, "unexpected binary change")
    return expected


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("original", type=Path)
    p.add_argument("new", type=Path)
    p.add_argument("--compare", type=Path, nargs=2, metavar=("FIRST", "SECOND"))
    a = p.parse_args()
    old = a.original.read_bytes()
    new = swap(old)
    require(swap(new) == old, "reversal")
    if a.compare:
        print(json.dumps(verify(*(f.read_bytes() for f in a.compare))))
    with a.new.open("xb") as output:
        output.write(new)
