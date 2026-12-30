#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Assemble the native, two-format demonstration kit on Windows."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"windows"))
import audit
from span_catalog import (TARGETS, check_exports, collect_target, combine, digest,
                          read_export, require, tsv, FIELDS)

NAME = "LeanAsm-Span"
MODULE = "Mathlib.Data.Bool.Basic"
SYMBOL = "lp_mathlib_Bool_xor3"


def run(*args):
    return subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True,
                          check=True, timeout=600).stdout


def dos(path):
    return path.read_text(encoding="utf-8").replace("\n", "\r\n").encode()


def assemble(args, folder):
    files = {"LICENSE": (ROOT/"LICENSE").read_bytes(),
             "README.txt": b"\xef\xbb\xbf"+dos(ROOT/"tests/span/Guide.txt"),
             "Win7-Test.cmd": dos(ROOT/"windows/Span-Test.cmd"),
             "Test-Span.sh": (ROOT/"linux/Span-Test.sh").read_bytes().replace(b"\r\n", b"\n")}
    roots, indexes, symbols = check_exports(args.root, "Mathlib")
    for key in ("lean4/LICENSE", "lean4/LICENSES", "mathlib/LICENSE"):
        files["LICENSES/"+key] = (roots[0]/"LICENSES"/key).read_bytes()
    exe = args.windows/"lean-span.exe"
    files["Windows/lean-span.exe"] = exe.read_bytes()
    require(exe.read_bytes() == (args.windows/"Native"/exe.name).read_bytes(), "Windows relink")
    for k in ("lean-assemble.exe", "lean-object.exe", "lean-link.exe"):
        files["Windows/"+k] = (args.tools/k).read_bytes()
    files["Windows/lean-elf.exe"] = args.elf.read_bytes()
    for k in ("span.s", "sha256.s", "OBJECTS.txt", "IMAGE.txt"):
        files["Sources/Windows/"+k] = (args.windows/"Sources"/k).read_bytes()
    require(files["Sources/Windows/IMAGE.txt"].decode().strip() == digest(exe.read_bytes()), "image")
    for k in ("span.s", "pack-sha256.s"):
        files["Sources/Linux/"+k] = (args.linux/k).read_bytes()
    for k in ("lean-span", "lean-object", "lean-assemble"):
        name = k if k == "lean-span" else k+"-scalar"
        data = (args.linux/name).read_bytes()
        require(data[:7] == b"\x7fELF\x02\x01\x01" and data[16:20] == b"\x02\0\x3e\0", k)
        files["Linux/"+k] = data

    obj = args.tools/"lean-object.exe"
    asm = args.tools/"lean-assemble.exe"
    both = []
    for target, base, index, by_name in zip(TARGETS, roots, indexes, symbols, strict=True):
        row, = (r for r in index if r["module"] == MODULE)
        sub = folder/target
        sub.mkdir()
        for key in (".lean", ".c"):
            content = read_export(base, row, key)
            require(files.setdefault("Basic"+key, content) == content, key)
        data = {suffix: read_export(base, row, suffix) for suffix in (".s", ".o", ".disasm.txt")}
        for suffix, key in ((".s", "Compiler.s"), (".o", "Basic.o"), (".disasm.txt", "Compiler.disasm.txt")):
            files[target+"/"+key] = data[suffix]
        path = sub/"Basic.o"
        path.write_bytes(data[".o"])
        code = sub/"Recovered.s"
        rebuilt = sub/"Rebuilt.o"
        listing = sub/"Listing.txt"
        if target == "Windows":
            run(obj, path, code)
            run(obj, "--listing", path, listing)
            run(asm, code, rebuilt)
        else:
            run(args.elf, "--recover", path, code)
            run(args.elf, "--listing", path, listing)
            run(args.elf, code, rebuilt)
        require(rebuilt.read_bytes() == data[".o"], target, "reassembly")
        files[target+"/Listing.txt"] = listing.read_bytes()
        files[target+"/Recovered.s"] = code.read_bytes()
        table = run(exe, "--table", path)
        files[target+"/Functions.tsv"] = table
        files[target+"/Code.txt"] = run(exe, "--show", SYMBOL, path)
        files[target+"/Find.tsv"] = run(exe, "--find", "xor3", path)
        result = collect_target(target, table, by_name[MODULE], data[".o"], data[".s"], data[".disasm.txt"])
        require(len(result) == 9 and result[SYMBOL.encode()][3] == 36, target)
        both.append(result)
    files["Paired.tsv"] = tsv([FIELDS, *combine(MODULE, files["Basic.c"], *both)])
    pe = folder/"PE"
    pe.mkdir()
    for k, data in files.items():
        if k.endswith(".exe"):
            (pe/Path(k).name).write_bytes(data)
    report = audit.audit(pe)
    require(report.count("\nPASS\t") == 5, "expected five PE files")
    files["Windows/Win7-PE.txt"] = report.replace("\n", "\r\n").encode()
    files["SHA256SUMS.txt"] = "".join(f"{digest(v)}  {k}\n" for k, v in sorted(files.items())).encode()
    return files


def package(files, output):
    with zipfile.ZipFile(output, "x") as z:
        for k, data in sorted(files.items()):
            entry = zipfile.ZipInfo(NAME+"/"+k)
            entry.create_system = 3
            mode = 0o100755 if k.endswith((".sh", ".exe")) or k.startswith("Linux/lean-") else 0o100644
            entry.external_attr = mode << 16
            z.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(output) as z:
        require(len(z.infolist()) == len(files), "wrong member count")
        for k, data in files.items():
            require(z.read(NAME+"/"+k) == data, k)
    print("Verified", len(files), "files", digest(output.read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for opt in ("windows", "linux", "tools", "elf", "root", "out"):
        p.add_argument("--"+opt, type=Path, required=True)
    a = p.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        package(assemble(a, Path(temp)), a.out)
