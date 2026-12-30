#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build lean-edges with GNU tools and optionally reassemble and relink it natively."""
import argparse
import os
from pathlib import Path

import audit
from build import ROOT, run, coff
from build_c_u64 import digest, require


def gnu_link(folder, prefix, output, *units):
    run(prefix + "ld", "-m", "i386pep", "--subsystem", "console:6.1", "--major-os-version", "6",
        "--minor-os-version", "1", "--stack", "33554432,4194304", "--no-insert-timestamp",
        "--dynamicbase", "--nxcompat", "--disable-high-entropy-va", "-s", "-e", "win_start",
        "-o", output, *units, "-lkernel32", "-lshell32", "-lbcrypt", cwd=folder)
    audit.inspect(output.read_bytes())


def build(folder, prefix, tools):
    folder.mkdir(parents=True)
    units = []
    inputs = [("system", ROOT/"windows/system.s"), ("edges", ROOT/"lean4/lean-edges.s"),
              ("catalog_memory", ROOT/"mathlib4/catalog_memory.s")]
    for k, file in inputs:
        if k != "system":
            text = ("\n".join(coff(file))+"\n").encode()
            file = folder/(k+".s")
            file.write_bytes(text)
        obj = folder/(k+".o")
        run(prefix+"as", "--64", "--defsym", "WIN64=1", "-I", ROOT/"mathlib4",
            "-I", ROOT/"windows", "-I", ROOT, "-o", obj, file, cwd=ROOT)
        units.append(obj)
    output = folder/"lean-edges.exe"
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
    print("PASS - lean-edges", digest(output))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path, help="new folder")
    p.add_argument("--prefix", default="" if os.name == "nt" else "x86_64-w64-mingw32-")
    p.add_argument("--tools", type=Path, help="also build with the three LeanAsm assembly tools")
    a = p.parse_args()
    build(a.out.resolve(), a.prefix, a.tools.resolve(strict=True) if a.tools else None)
