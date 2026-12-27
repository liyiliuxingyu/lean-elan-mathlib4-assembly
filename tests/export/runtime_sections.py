#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Export executable sections of the recorded native builds for decoder_check.c."""
import argparse
import hashlib
from pathlib import Path
import struct
import zipfile

from decoder_sections import require, sections

# Path under outputs/Assembly, archive digest, objects, executable sections, bytes.
# Pin the original archives. The Linux zip also has three duplicate entry
# objects and a linked example's input. Only units/ contains the build units.
INPUTS = {
    "lean": ("Windows/Runtime/Runtime.zip",
             "f9726949f7ae1cc859347ca14fd2c14842c70f9422efe5fb30d9084220c04191",
             77, 3687, 818174),
    "solver": ("Windows/Solver/CaDiCaL-Windows-x64.zip",
               "21d165e54d8526c2bfba8459403e44da062fa6c386fdb2ce3c3ec97dd1cb16b4",
               92, 2642, 1156272),
    "elf": ("Linux/Runtime/Runtime.zip",
            "d6df7685055e3824e5461c4eb537158d3d15b4ab2b4e15ccc1b03bbe6c71ef51",
            170, 4511, 1877683),
    "elan": ("Windows/Elan/Sources/Elan-Windows-x64-Inspect.zip",
             "a3d8ed9abcce7fb40bbb60738d0072a323bc4764dde0b722a4c9c667675a6a52",
             609, 2449, 6584302),
}


def objects(root, group):
    relative, digest, expected, _, _ = INPUTS[group]
    with (root / relative).open("rb") as stream:
        require(hashlib.file_digest(stream, "sha256").hexdigest() == digest,
                f"unrecognized archive {relative}")
        stream.seek(0)
        with zipfile.ZipFile(stream) as archive:
            names = [n for n in archive.namelist()
                     if n.endswith(".o") and (group != "elf" or n.startswith("units/"))]
            require(len(names) == len(set(names)) == expected, "unit count")
            for name in names:
                yield name, archive.read(name)


def export(root, out, group):
    count = total = empty = 0
    target = "linux" if group == "elf" else "windows"
    with out.open("xb") as dest:
        for name, obj in objects(root, group):
            before = count
            for start, size in sections(obj, target):
                if not size:
                    continue
                require(start and start + size <= len(obj), f"invalid executable section in {name}")
                dest.write(struct.pack("<I", size))
                dest.write(obj[start:start + size])
                count += 1
                total += size
            empty += count == before
    require((count, total) == INPUTS[group][3:], f"unexpected {group} code size")
    print(group, INPUTS[group][2], "objects,", empty, "without code,", count, "sections,", total, "code bytes")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("assembly_root", type=Path)
    cli.add_argument("out", type=Path)
    cli.add_argument("--elan", action="store_true", help="include the separate Elan inspection archive")
    args = cli.parse_args()
    root = args.assembly_root.resolve(strict=True)
    require(not args.out.resolve().is_relative_to(root), "keep output outside the input tree")
    args.out.mkdir(parents=True, exist_ok=False)
    for group in INPUTS:
        if group == "elan" and not args.elan:
            continue
        export(root, args.out / (group + ".bin"), group)


if __name__ == "__main__":
    main()
