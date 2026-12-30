#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build lean-c-extern with GNU tools and optionally reassemble and relink it natively."""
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
        "-o", output, *units, "-lkernel32", "-lshell32", cwd=folder)
    audit.inspect(output.read_bytes())


def build(folder, prefix, tools):
    folder.mkdir(parents=True)
    units = []
    for k, file in [("extern", ROOT/"lean4/lean-c-extern.s"), ("sha256", ROOT/"mathlib4/sha256.s")]:
        if k == "sha256":
            text = ("\n".join(coff(file))+"\n").encode()
            file = folder/"sha256.s"
            file.write_bytes(text)
        obj = folder/(k+".o")
        run(prefix+"as", "--64", "--defsym", "WIN64=1", "-I", ROOT, "-o", obj, file, cwd=ROOT)
        units.append(obj)
    wide = folder/"wide.o"
    run(prefix+"as", "--64", "-I", ROOT, "--defsym", "WIDE_SYMBOLS=1", "-o", wide,
        ROOT/"windows/lean-link.s", cwd=ROOT)
    host = folder/"host.o"
    run(prefix+"as", "--64", "--defsym", "WIN64=1", "-o", host,
        ROOT/"tests/uint64/scalar/extern/Host.s", cwd=ROOT)
    pairs = [("lean-c-extern.exe", units), ("lean-link-wide.exe", [wide, units[1]])]
    for file, objects in pairs:
        gnu_link(folder, prefix, folder/file, *objects)
        print("GNU link", file, digest(folder/file))
    if tools:
        src, rebuilt = folder/"Sources", folder/"Native"
        src.mkdir()
        rebuilt.mkdir()
        records = []
        for obj in [*units, wide, host]:
            out = rebuilt/obj.name
            asm = src/(obj.stem+".s")
            run(tools/"lean-object.exe", "--image", obj, asm)
            run(tools/"lean-assemble.exe", "--expect", digest(obj), asm, out)
            require(out.read_bytes() == obj.read_bytes(), obj)
            records.append(obj.stem + " " + digest(obj) + "\n")
        (src/"OBJECTS.txt").write_bytes("".join(records).encode())
        for file, objects in pairs:
            pin = digest(folder/file)
            run(tools/"lean-link.exe", "--expect", pin, "win_start", rebuilt/file,
                *(rebuilt/u.name for u in objects))
            require((rebuilt/file).read_bytes() == (folder/file).read_bytes(), file)
            (src/(file+".txt")).write_bytes((pin+"\n").encode())
        print("PASS - four COFF objects, compiler and long-name linker reproduced")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path, help="new folder")
    p.add_argument("--prefix", default="" if os.name == "nt" else "x86_64-w64-mingw32-")
    p.add_argument("--tools", type=Path, help="also build with the three LeanAsm assembly tools")
    a = p.parse_args()
    build(a.out.resolve(), a.prefix, a.tools.resolve(strict=True) if a.tools else None)
