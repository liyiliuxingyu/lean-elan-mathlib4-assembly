#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the optional library linker and the single-process x86-64 CLI."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

from build_shelf import ROOT, SCALAR, SUFFIX, IDLE, require, digest

WINDOWS = os.name == "nt"
if WINDOWS:
    sys.path.insert(0, str(ROOT/"windows"))
    from build import coff
    from build_chars import gnu_link


def run(*args, work=ROOT):
    subprocess.run([str(x) for x in args], cwd=work, check=True)


def build(out, tools, prefix):
    keys = [f"G{i:03}" for i in range(216) if i not in IDLE]
    rebuilt, records = out/"Native", out/"Records"
    rebuilt.mkdir()
    flags = ["--defsym", "LIBRARY_LINK=1"]
    parts = []
    if WINDOWS:
        bootstrap = out/"sha256.s"
        bootstrap.write_bytes(("\n".join(coff(ROOT/"mathlib4/sha256.s"))+"\n").encode())
        parts.append(("Link", ROOT/"windows/lean-link.s", [*flags, "--defsym", "SCALAR_LINK=1"]))
        parts.append(("Hash", bootstrap, []))
    else:
        parts.append(("Link", ROOT/"linux/lean-link-scalar.s", flags))
    parts.append(("Entry", SCALAR/"Shelf.s", []))
    hashes = []
    for k, src, defines in parts:
        obj, asm, again = out/(k+".o"), records/(k+".s"), rebuilt/(k+".o")
        run(prefix+"as", "--64", "-I", ROOT, "-I", out, "-I", ROOT/"mathlib4", "-I", ROOT/"windows",
            *(["--defsym", "WIN64=1"] if WINDOWS else []), *defines, "-o", obj, src)
        sha = digest(obj.read_bytes())
        hashes.append(sha+"  "+obj.name+"\n")
        run(tools/("lean-object.exe" if WINDOWS else "lean-object-scalar"), "--image", obj, asm)
        if WINDOWS:
            run(tools/"lean-assemble.exe", "--expect", sha, asm, again)
        else:
            run(tools/"lean-assemble-scalar", asm, again)
        require(obj.read_bytes() == again.read_bytes(), k, "driver image")
    linker = out/("lean-link-library"+SUFFIX)
    primary, target = out/("Lean216"+SUFFIX), rebuilt/("Lean216"+SUFFIX)
    if WINDOWS:
        gnu_link(out, prefix, linker, out/"Link.o", out/"Hash.o")
        copy = rebuilt/linker.name
        run(tools/"lean-link.exe", "--expect", digest(linker.read_bytes()), "win_start",
            copy, rebuilt/"Link.o", rebuilt/"Hash.o")
    else:
        opts = ["-m", "elf_x86_64", "-static", "--no-undefined", "-e", "_start", "--build-id=none", "-s"]
        copy = rebuilt/linker.name
        run(prefix+"ld", *opts, "-o", linker, out/"Link.o")
        run(prefix+"ld", *opts, "-o", copy, rebuilt/"Link.o")
    require(linker.read_bytes() == copy.read_bytes(), "linker mismatch")
    groups, aliases = [], []
    for k in keys:
        obj, renamed = k+".o", k+"-gnu.o"
        run(prefix+"objcopy", "--redefine-sym", "lean_u64_eval="+k+"_lean_u64_eval", obj, renamed, work=out)
        aliases.append(renamed)
        groups += ["--group", k, obj, "--end"] if WINDOWS else [k, obj]
    if WINDOWS:
        gnu_link(out, prefix, primary, out/"Entry.o", *aliases)
        run(copy, "--expect", digest(primary.read_bytes()), "win_start", target,
            rebuilt/"Entry.o", *groups, work=out)
    else:
        run(prefix+"ld", "-m", "elf_x86_64", "-s", "--build-id=none", "-z", "noexecstack",
            "-T", SCALAR/"Scalar.ld", "-o", primary, out/"Entry.o", *aliases, work=out)
        run(copy, target, rebuilt/"Entry.o", *groups, work=out)
    require(primary.read_bytes() == target.read_bytes(), "GNU and native outputs differ")
    run(target, "--test")
    for image in linker, primary:
        hashes.append(digest(image.read_bytes())+"  "+image.name+"\n")
    (out/"Native.txt").write_bytes("".join(hashes).encode())
    print("PASS - both link paths match", digest(primary.read_bytes()), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--units", required=True, type=Path)
    p.add_argument("--tools", required=True, type=Path)
    p.add_argument("--prefix", default="")
    a = p.parse_args()
    build(a.units.resolve(strict=True), a.tools.resolve(strict=True), a.prefix)
