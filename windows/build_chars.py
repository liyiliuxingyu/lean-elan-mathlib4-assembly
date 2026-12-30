#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the optional scalar linker, GNU control and the UnicodeLinter driver."""
import argparse
import os
from pathlib import Path

import audit
from build import ROOT, run, coff
from build_c_u64 import digest, require

HERE = ROOT/"tests/uint64/scalar/chars"
NAMES = ("Space", "Printable", "Ascii", "Allowed")
C_HASH = "0b541c5ff6ee26a5d4bd9baf172c1b77f7502b32cba006bb6f49dae2a8d7b39a"
EXPORTS = (
    "lp_mathlib___private_Mathlib_Tactic_Linter_TextBased_UnicodeLinter_0__Mathlib_Linter_TextBased_UnicodeLinter_ASCII_allowedWhitespace",
    "lp_mathlib___private_Mathlib_Tactic_Linter_TextBased_UnicodeLinter_0__Mathlib_Linter_TextBased_UnicodeLinter_ASCII_printable",
    "lp_mathlib___private_Mathlib_Tactic_Linter_TextBased_UnicodeLinter_0__Mathlib_Linter_TextBased_UnicodeLinter_ASCII_allowed",
    "lp_mathlib_Mathlib_Linter_TextBased_UnicodeLinter_isAllowedCharacter",
)


def example(name):
    return EXPORTS[NAMES.index(name)]


def gnu_link(folder, prefix, output, *units):
    run(prefix + "ld", "-m", "i386pep", "--subsystem", "console:6.1", "--major-os-version", "6",
        "--minor-os-version", "1", "--stack", "33554432,4194304", "--no-insert-timestamp",
        "--dynamicbase", "--nxcompat", "--disable-high-entropy-va", "-s", "-e", "win_start",
        "-o", output, *units, "-lkernel32", "-lshell32", "-lbcrypt", cwd=folder)
    audit.inspect(output.read_bytes())


def build(folder, prefix, tools, compiler, source):
    require(digest(source) == C_HASH, source)
    folder.mkdir(parents=True)
    src, rebuilt = folder/"Sources", folder/"Native"
    src.mkdir()
    rebuilt.mkdir()
    units, records = [], []
    for k, file in [("linker", ROOT/"windows/lean-link.s"), ("sha256", ROOT/"mathlib4/sha256.s"),
                    ("entry", HERE/"Entry.s")]:
        flags = ["--defsym", "WIN64=1"]
        if k == "linker":
            flags += ["--defsym", "SCALAR_LINK=1"]
        if k == "sha256":
            text = ("\n".join(coff(file))+"\n").encode()
            file = folder/"sha256.s"
            file.write_bytes(text)
        obj = folder/(k+".o")
        run(prefix+"as", "--64", "-I", ROOT/"mathlib4", "-I", ROOT/"windows", "-I", ROOT,
            *flags, "-o", obj, file, cwd=ROOT)
        out = rebuilt/obj.name
        asm = src/(k+".s")
        run(tools/"lean-object.exe", "--image", obj, asm)
        run(tools/"lean-assemble.exe", "--expect", digest(obj), asm, out)
        require(out.read_bytes() == obj.read_bytes(), obj)
        units.append(obj)
        records.append(k + " " + digest(obj) + "\n")
    (src/"OBJECTS.txt").write_bytes("".join(records).encode())
    linker = folder/"lean-link-scalar.exe"
    gnu_link(folder, prefix, linker, *units[:2])
    link = rebuilt/linker.name
    run(tools/"lean-link.exe", "--expect", digest(linker), "win_start", link,
        *(rebuilt/u.name for u in units[:2]))
    require(link.read_bytes() == linker.read_bytes(), link)
    (src/"IMAGE.txt").write_bytes((digest(link)+"\n").encode())
    groups, aliases = [], []
    for k in NAMES:
        obj, renamed = folder/(k+".o"), folder/(k+"-gnu.o")
        run(compiler, "--object", example(k), source, obj)
        run(prefix+"objcopy", "--redefine-sym", "lean_u64_eval="+k+"_lean_u64_eval", obj, renamed)
        aliases.append(renamed)
        groups += ["--group", k, obj, "--end"]
    output = folder/"MathChars.exe"
    gnu_link(folder, prefix, output, units[2], *aliases)
    run(link, "--expect", digest(output), "win_start", rebuilt/output.name,
        rebuilt/"entry.o", *groups)
    require(output.read_bytes() == (rebuilt/output.name).read_bytes(), output)
    (src/"CHARS.txt").write_bytes((digest(output)+"\n").encode())
    print("PASS - scalar linker", digest(linker), "chars", digest(output))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path, help="new folder")
    p.add_argument("--prefix", default="" if os.name == "nt" else "x86_64-w64-mingw32-")
    p.add_argument("--tools", required=True, type=Path)
    p.add_argument("--compiler", required=True, type=Path)
    p.add_argument("--source", required=True, type=Path, help="Mathlib/Tactic/Linter/TextBased/UnicodeLinter.c")
    a = p.parse_args()
    build(a.out.resolve(), a.prefix, a.tools.resolve(strict=True),
          a.compiler.resolve(strict=True), a.source.resolve(strict=True))
