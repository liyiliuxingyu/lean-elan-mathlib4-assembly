#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build lean-axioms with GNU tools and optionally reassemble and relink it natively."""
import argparse
import os
from pathlib import Path

from build_span import gnu_link
from build import ROOT, run, coff
from build_c_u64 import digest, require


def build(folder, prefix, tools):
    folder.mkdir(parents=True)
    units = []
    for k, file in [("axioms", ROOT/"lean4/lean-axioms.s"), ("sha256", ROOT/"mathlib4/sha256.s")]:
        if k == "sha256":
            text = ("\n".join(coff(file))+"\n").encode()
            file = folder/"sha256.s"
            file.write_bytes(text)
        obj = folder/(k+".o")
        run(prefix+"as", "--64", "--defsym", "WIN64=1", "-I", ROOT, "-o", obj, file, cwd=ROOT)
        units.append(obj)
    output = folder/"lean-axioms.exe"
    gnu_link(folder, prefix, output, *units)
    if tools:
        src, rebuilt = folder/"Sources", folder/"Native"
        src.mkdir()
        rebuilt.mkdir()
        records = []
        for obj in units:
            out = rebuilt/obj.name
            asm = src/(obj.stem+".s")
            run(tools/"lean-object.exe", "--image", obj, asm)
            run(tools/"lean-assemble.exe", "--expect", digest(obj), asm, out)
            require(out.read_bytes() == obj.read_bytes(), obj)
            records.append(obj.stem + " " + digest(obj) + "\n")
        (src/"OBJECTS.txt").write_bytes("".join(records).encode())
        link = rebuilt/output.name
        run(tools/"lean-link.exe", "--expect", digest(output), "win_start", link,
            *(rebuilt/u.name for u in units))
        require(link.read_bytes() == output.read_bytes(), link)
        (src/"IMAGE.txt").write_bytes((digest(output)+"\n").encode())
    print("PASS - lean-axioms", digest(output))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path, help="new folder")
    p.add_argument("--prefix", default="" if os.name == "nt" else "x86_64-w64-mingw32-")
    p.add_argument("--tools", type=Path, help="also build with the three LeanAsm assembly tools")
    a = p.parse_args()
    build(a.out.resolve(), a.prefix, a.tools.resolve(strict=True) if a.tools else None)
