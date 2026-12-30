#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the standalone Windows reader for Lean-generated UInt64 or scalar functions."""
import argparse
from hashlib import sha256
import os
from pathlib import Path

import audit
from build import ROOT, coff, run


def require(value, why):
    if not value:
        raise ValueError(why)


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def build(folder, prefix, native, scalar=False, flow=False, pair=False, tags=False, ctz=False, chars=False, closed=False):
    flow = flow or pair or tags
    scalar = scalar or flow or ctz or chars or closed
    program = ("lean-c-closed.exe" if closed else
               "lean-c-chars.exe" if chars else
               "lean-c-ctz.exe" if ctz else "lean-c-tags.exe" if tags else
               "lean-c-pair.exe" if pair else "lean-c-flow.exe" if flow else
               "lean-c-scalar.exe" if scalar else "lean-c-u64.exe")
    folder.mkdir(parents=True)
    units = []
    inputs = ["windows/system", "lean/frontend/main", "lean4/uint64-compiler"]
    if chars or closed:
        inputs.append("mathlib4/sha256")
    for name in inputs:
        src = ROOT / (name + ".s")
        obj = folder / (src.stem + ".o")
        asm = obj.with_suffix(".s")
        flags = ["--defsym", "WIN64=1"]
        if name == "windows/system":
            asm.write_bytes(src.read_bytes().replace(b"\r\n", b"\n"))
        else:
            if name == "lean/frontend/main":
                flags.extend(["--defsym", "U64_COMPILER=1"])
            flags.extend(["--defsym", "U64_FROM_C=1"])
            if scalar:
                flags.extend(["--defsym", "C_SCALAR=1"])
            if flow:
                flags.extend(["--defsym", "C_FLOW=1"])
            if closed:
                flags.extend(["--defsym", "C_CLOSED=1"])
            if chars:
                flags.extend(["--defsym", "C_CHARS=1"])
            if ctz:
                flags.extend(["--defsym", "C_CTZ=1"])
            if tags:
                flags.extend(["--defsym", "C_TAGS=1"])
            if pair:
                flags.extend(["--defsym", "C_PAIR=1"])
            asm.write_bytes(("\n".join(coff(src)) + "\n").encode())
        run(prefix + "as", "--64", "-I", ROOT/"mathlib4", "-I", ROOT/"windows",
            "-I", ROOT, *flags, "-o", obj, asm, cwd=ROOT)
        units.append(obj)
    target = folder/program
    run(prefix + "ld", "-m", "i386pep", "--subsystem", "console:6.1",
        "--major-os-version", "6", "--minor-os-version", "1", "--stack", "33554432,4194304",
        "--no-insert-timestamp", "--dynamicbase", "--nxcompat", "--disable-high-entropy-va",
        "-s", "-e", "win_start", "-o", target, *units, "-lkernel32", "-lshell32", "-lbcrypt",
        cwd=folder)
    audit.inspect(target.read_bytes())
    print("GNU link", digest(target))
    if native is None:
        return
    # Use only the existing assembly toolchain for the second build.
    sources, second = folder/"Sources", folder/"Native"
    sources.mkdir()
    second.mkdir()
    records = []
    rebuilt = []
    for item in units:
        text = sources/item.with_suffix(".s").name
        obj = second/item.name
        run(native/"lean-object.exe", "--image", item, text)
        run(native/"lean-assemble.exe", "--expect", digest(item), text, obj)
        require(obj.read_bytes() == item.read_bytes(), item)
        records.append(item.stem + " " + digest(item) + "\n")
        rebuilt.append(obj)
    result = second/target.name
    run(native/"lean-link.exe", "--expect", digest(target), "win_start", result, *rebuilt)
    require(target.read_bytes() == result.read_bytes(), result)
    (sources/"OBJECTS.txt").write_bytes("".join(records).encode("ascii"))
    (sources/"IMAGE.txt").write_bytes((digest(result) + "\n").encode("ascii"))
    number = "four" if chars or closed else "three"
    print(f"PASS - {number} COFF files and {program} rebuilt with the assembly tools")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path, help="new folder")
    p.add_argument("--prefix", default="" if os.name == "nt" else "x86_64-w64-mingw32-")
    p.add_argument("--tools", type=Path, help="Windows bin directory built with --tests --with-linker")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--closed", action="store_true", help="specialize a checked order closure or ASCII slice")
    mode.add_argument("--chars", action="store_true", help="specialize the UnicodeLinter predicates")
    mode.add_argument("--ctz", action="store_true", help="compile checked nonzero trailing-zero loops")
    mode.add_argument("--tags", action="store_true", help="also lower helpers returning small naturals")
    mode.add_argument("--pair", action="store_true", help="link scalar calls across two modules")
    mode.add_argument("--flow", action="store_true", help="also expand typed local joins")
    mode.add_argument("--scalar", action="store_true", help="support narrow operands and structured branches")
    a = p.parse_args()
    build(a.out.resolve(), a.prefix, a.tools.resolve(strict=True) if a.tools else None, a.scalar, a.flow, a.pair, a.tags, a.ctz, a.chars, a.closed)
