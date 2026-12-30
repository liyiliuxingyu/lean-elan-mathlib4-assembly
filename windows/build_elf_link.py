#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the five x64 Windows tools and reassemble and relink all five natively."""
import argparse
import json
from pathlib import Path

import audit
import verify_build
from build import ROOT, run, coff
from build_c_u64 import digest, require


def gnu_link(folder, prefix, output, *units):
    run(prefix + "ld", "-m", "i386pep", "--subsystem", "console:6.1", "--major-os-version", "6",
        "--minor-os-version", "1", "--stack", "33554432,4194304", "--no-insert-timestamp",
        "--dynamicbase", "--nxcompat", "--disable-high-entropy-va", "-s", "-e", "win_start",
        "-o", output, *units, "-lkernel32", "-lshell32",
        *(["-lbcrypt"] if output.name == "lean-link-elf.exe" else []), cwd=folder)
    audit.inspect(output.read_bytes())


def build(folder, prefix, tools):
    folder.mkdir(parents=True)
    catalog = verify_build.records(json.loads(verify_build.PROFILE.read_bytes()))
    (folder/"verify-catalog.inc").write_bytes(catalog.encode("ascii"))
    units = {}
    inputs = [("verify", ROOT/"windows/verify.s"), ("system", ROOT/"windows/system.s"), ("link-elf", ROOT/"linux/lean-link-elf.s"),
              ("sha256", ROOT/"mathlib4/sha256.s"), ("link", ROOT/"windows/lean-link.s"),
              ("object-elf", ROOT/"windows/lean-object.s"),
              ("assemble-elf", ROOT/"windows/lean-assemble.s")]
    for k, file in inputs:
        extra = ["--defsym", "SCALAR_ELF=1"] if k in ("object-elf", "assemble-elf") else []
        if file.parent.name != "windows":
            text = ("\n".join(coff(file))+"\n").encode()
            file = folder/(k+".s")
            file.write_bytes(text)
        obj = folder/(k+".o")
        run(prefix+"as", "--64", "--defsym", "WIN64=1", *extra, "-I", ROOT/"mathlib4",
            "-I", ROOT/"windows", "-I", ROOT, "-I", folder, "-o", obj, file, cwd=ROOT)
        units[k] = obj
    programs = {
        "VerifyAssembly.exe": ["verify", "sha256"],
        "lean-link.exe": ["link", "sha256"],
        "lean-link-elf.exe": ["system", "link-elf", "sha256"],
        "lean-object-elf.exe": ["object-elf", "sha256"],
        "lean-assemble-elf.exe": ["assemble-elf", "sha256"],
    }
    for name, keys in programs.items():
        gnu_link(folder, prefix, folder/name, *(units[k] for k in keys))
    reader = tools/"lean-object.exe" if tools else folder/"lean-object-elf.exe"
    assembler = tools/"lean-assemble.exe" if tools else folder/"lean-assemble-elf.exe"
    linker = (tools or folder)/"lean-link.exe"
    src, rebuilt = folder/"Sources", folder/"Native"
    src.mkdir()
    rebuilt.mkdir()
    records = []
    for obj in units.values():
        out = rebuilt/obj.name
        asm = src/(obj.stem+".s")
        run(reader, "--image", obj, asm)
        run(assembler, "--expect", digest(obj), asm, out)
        require(out.read_bytes() == obj.read_bytes(), obj)
        records.append(obj.stem + " " + digest(obj) + "\n")
    (src/"OBJECTS.txt").write_bytes("".join(records).encode())
    images = []
    for name, keys in programs.items():
        link = rebuilt/name
        run(linker, "--expect", digest(folder/name), "win_start", link,
            *(rebuilt/units[k].name for k in keys))
        require(link.read_bytes() == (folder/name).read_bytes(), link)
        images.append(name + " " + digest(link) + " " + " ".join(keys) + "\n")
    (src/"IMAGES.txt").write_bytes("".join(images).encode())
    for name in programs:
        print("PASS", name, digest(folder/name))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path, help="new folder")
    p.add_argument("--prefix", default="")
    p.add_argument("--tools", type=Path, help="optional external LeanAsm seed folder")
    a = p.parse_args()
    build(a.out.resolve(), a.prefix, a.tools.resolve(strict=True) if a.tools else None)
