#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build lean-slice and verify its own assembly round trip with the ELF/COFF kit."""
import argparse
from pathlib import Path

from build import ROOT, run
from build_c_u64 import digest, require
from build_elf_link import gnu_link


def build(out, prefix, tools):
    out.mkdir(parents=True)
    obj = out / "slice.o"
    tool = out / "lean-slice.exe"
    run(prefix + "as", "--64", "--defsym", "WIN64=1", "-I", ROOT, "-o", obj,
        ROOT / "linux/lean-slice.s", cwd=ROOT)
    gnu_link(out, prefix, tool, obj)
    run(tool, "--help")
    if tools:
        src = out / "slice.s"
        new = out / "Native"
        new.mkdir()
        run(tools / "lean-object-elf.exe", "--image", obj, src)
        run(tools / "lean-assemble-elf.exe", "--expect", digest(obj), src, new / "slice.o")
        run(tools / "lean-link.exe", "--expect", digest(tool), "win_start",
            new / tool.name, new / "slice.o")
        for file in [tool, obj]:
            require(file.read_bytes() == (new / file.name).read_bytes(), file.name)
    print("PASS lean-slice.exe", digest(tool))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--prefix", default="")
    cli.add_argument("--out", type=Path, required=True, help="new output directory")
    cli.add_argument("--tools", type=Path, help="path to the Windows ELF and COFF tools")
    a = cli.parse_args()
    build(a.out.resolve(), a.prefix, a.tools.resolve(strict=True) if a.tools else None)
