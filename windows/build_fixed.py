#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the native fixed-layout module packer and verify it with an optional assembly seed."""
import argparse
from pathlib import Path

import audit
from build import ROOT, run, coff
from build_c_u64 import digest, require


def gnu_link(folder, prefix, output, *units):
    run(prefix + "ld", "-m", "i386pep", "--subsystem", "console:6.1", "--major-os-version", "6",
        "--minor-os-version", "1", "--stack", "33554432,4194304", "--no-insert-timestamp",
        "--dynamicbase", "--nxcompat", "--disable-high-entropy-va", "-s", "-e", "win_start",
        "-o", output, *units, "-lkernel32", "-lshell32",
        cwd=folder)
    audit.inspect(output.read_bytes())


def build(folder, prefix, tools, repack=False, fields=False):
    require(not (fields and repack), "select one module format")
    unit = "fieldpack" if fields else "repack" if repack else "fixed"
    exe = "lean-" + unit + ".exe"
    folder.mkdir(parents=True)
    units = {}
    inputs = [(unit, ROOT/"windows/lean-pack.s"), ("sha256", ROOT/"mathlib4/sha256.s")]
    for k, file in inputs:
        extra = ["--defsym", "PACK_FIXED=1"] if k == unit else []
        if k == unit and (repack or fields):
            extra += ["--defsym", "RELOC_TEXT=1"]
        if k == unit and fields:
            extra += ["--defsym", "PAYLOAD_TEXT=1"]
        if file.parent.name != "windows":
            text = ("\n".join(coff(file))+"\n").encode()
            file = folder/(k+".s")
            file.write_bytes(text)
        obj = folder/(k+".o")
        run(prefix+"as", "--64", "--defsym", "WIN64=1", *extra, "-I", ROOT/"mathlib4",
            "-I", ROOT/"windows", "-I", ROOT, "-I", folder, "-o", obj, file, cwd=ROOT)
        units[k] = obj
    programs = {exe: [unit, "sha256"]}
    for name, keys in programs.items():
        gnu_link(folder, prefix, folder/name, *(units[k] for k in keys))
    if not tools:
        print("PASS", exe, digest(folder/exe))
        return
    reader = tools/"lean-object-elf.exe"
    assembler = tools/"lean-assemble-elf.exe"
    linker = tools/"lean-link.exe"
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
    p.add_argument("--tools", type=Path, help="optional Stage 141 Windows seed folder")
    p.add_argument("--repack", action="store_true", help="build lean-repack for .reloc64 sources")
    p.add_argument("--fields", action="store_true", help="build lean-fieldpack for .field64 sources")
    a = p.parse_args()
    build(a.out.resolve(), a.prefix, a.tools.resolve(strict=True) if a.tools else None, a.repack, a.fields)
