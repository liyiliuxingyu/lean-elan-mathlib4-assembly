#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build lean-reloc for Windows and verify its reconstruction with a separate seed."""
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


def build(folder, prefix, tools, compressed=False, library=False, symbol=False, table=False,
          fields=False, fieldlib=False, fieldview=False, front_elf=False):
    require(not front_elf or fieldview, "--front-elf requires --fieldview")
    folder.mkdir(parents=True)
    units = {}
    require(sum((compressed, library, symbol, table, fields, fieldlib, fieldview)) <= 1, "select one object profile")
    fields = fields or fieldlib or fieldview
    table = table or fields
    symbol = symbol or table
    compressed = compressed or symbol
    stem = "fieldview" if fieldview else "fieldlib" if fieldlib else "fields" if fields else "table" if table else "symbol" if symbol else "library" if library else "reloc-z" if compressed else "reloc"
    app = "lean-" + stem + ".exe"
    inputs = [(stem, ROOT/"linux/lean-reloc.s")]
    if compressed:
        inputs.append(("inflate", ROOT/"elan/inflate.s"))
    inputs.append(("sha256", ROOT/"mathlib4/sha256.s"))
    for k, file in inputs:
        extra = ["--defsym", "RELOC_Z=1"] if compressed and k == stem else []
        if symbol and k == stem:
            extra += ["--defsym", "SYMBOL_TEXT=1"]
        if table and k == stem:
            extra += ["--defsym", "TABLE_TEXT=1"]
        if fields and k == stem:
            extra += ["--defsym", "PAYLOAD_TEXT=1"]
        if fieldview and k == stem:
            extra += ["--defsym", "FIELD_VIEW=1"]
            if front_elf:
                extra += ["--defsym", "FRONT_ELF=1"]
        if (library or fieldlib) and k == stem:
            extra += ["--defsym", "RELOC_LIBRARY=1"]
        if k in ("sha256", "inflate"):
            text = ("\n".join(coff(file))+"\n").encode()
            file = folder/(k+".s")
            file.write_bytes(text)
        obj = folder/(k+".o")
        run(prefix+"as", "--64", "--defsym", "WIN64=1", *extra, "-I", ROOT/"mathlib4",
            "-I", ROOT/"windows", "-I", ROOT, "-I", folder, "-o", obj, file, cwd=ROOT)
        units[k] = obj
    programs = {app: list(units)}
    for name, keys in programs.items():
        gnu_link(folder, prefix, folder/name, *(units[k] for k in keys))
    if not tools:
        print("PASS", app, digest(folder/app))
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
    p.add_argument("--compressed", action="store_true", help="build lean-reloc-z with Elan inflate")
    p.add_argument("--library", action="store_true", help="build lean-library with COFF archives")
    p.add_argument("--symbol", action="store_true", help="build lean-symbol with typed symbol records")
    p.add_argument("--fields", action="store_true", help="build lean-fields with payload records")
    p.add_argument("--table", action="store_true", help="build lean-table for object metadata")
    p.add_argument("--fieldlib", action="store_true", help="build lean-fieldlib for .field64 archives")
    p.add_argument("--fieldview", action="store_true", help="build lean-fieldview for annotated listings")
    p.add_argument("--front-elf", action="store_true", help="also accept the section table immediately after the ELF header")
    a = p.parse_args()
    build(a.out.resolve(), a.prefix, a.tools.resolve(strict=True) if a.tools else None, a.compressed, a.library, a.symbol, a.table,
          a.fields, a.fieldlib, a.fieldview, a.front_elf)
