#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Pack this trusted, pinned Mathlib example on a Windows build host."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from check_link import GROUPS, vectors
from check_scalar import require
from table_page import build

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT/"windows"))
import audit
from build_scalar_link import C_HASH, example

NAME = "LeanAsm-Mathlib-C"
FIXED = {
    "Mathlib/Data/UInt.lean": "effe044995eb7c08e4350e8e2201e0f20f046aedd49cbbda75dae5b773d108e6",
    "input.c": C_HASH,
    "Compile.json": "51e98bfbf9bfb678c352ffd723f85f030d77471c12ed9a960ec3084ff20effc2",
    "Mathlib-LICENSE": "b40930bbcf80744c86c46a12bc9da056641d722716c378f5659b9e555ef833e1",
    "Module/Windows/Direct.o": "a39a0bb99f644fc76a47bf5dfc206dd6cad76572394da92f72652dab439ab82e",
    "Module/Linux/Direct.o": "4a43269d6d7e22a71222b07b39f950fffb3e98d12cbbca72c7edb0b0ea1ed93c",
}


def digest(data):
    return sha256(data).hexdigest()


def crlf(path):
    return path.read_text(encoding="utf-8").replace("\n", "\r\n").encode()


def collect(compiler, linker, tools, linux, reference, module, license_file):
    files = {"LICENSE": (ROOT/"LICENSE").read_bytes(), "Mathlib-LICENSE": license_file.read_bytes(),
             "README.txt": b"\xef\xbb\xbf"+crlf(HERE/"Guide.txt"),
             "Win7-Test.cmd": crlf(HERE/"Win7-Test.cmd"), "Full.cmd": crlf(HERE/"Full.cmd"),
             "input.c": (reference/"Mathlib/Data/UInt.c").read_bytes()}
    for k in ["Compile.json", "Mathlib/Data/UInt.lean", "Expected.txt"]:
        files[k] = (reference/k).read_bytes()
    for k in ["Oracle.lean", "Entry.s", "Scalar.ld", "Reference.s", "Test-Mathlib.sh"]:
        files[k] = (HERE/k).read_text(encoding="utf-8").encode()
    require(files["Expected.txt"] == b"".join(vectors()), "Lean output")
    require(files["Oracle.lean"] == (reference/"Oracle.lean").read_bytes(), "oracle")
    for target in ["Windows", "Linux"]:
        folder = module/target
        require((folder/"input.c").read_bytes() == files["input.c"], target)
        for k in ["Direct.o", "Clang.s", "Code.s", "Listing.txt"]:
            files[f"Module/{target}/{k}"] = (folder/k).read_bytes()
        for k in ["Clang.o", "Again.o"]:
            require((folder/k).read_bytes() == files[f"Module/{target}/Direct.o"], target, k)
    files["Module/Linux/target.h"] = (module/"Linux/target.h").read_bytes()
    for k, expected in FIXED.items():
        require(digest(files[k]) == expected, k)
    for k in ["lean", "lean-assemble", "lean-object", "lean-link"]:
        files[f"Windows/{k}.exe"] = (tools/(k+".exe")).read_bytes()
    for tag, folder, app, names in [
        ("Compiler", compiler, "lean-c-scalar", ["system", "main", "uint64-compiler"]),
        ("Link", linker, "lean-link-scalar", ["linker", "sha256", "entry"]),
    ]:
        table = ""
        for name in names:
            raw = (folder/(name+".o")).read_bytes()
            require((folder/"Native"/(name+".o")).read_bytes() == raw, tag, name)
            table += name+" "+digest(raw)+"\n"
            files[f"Sources/{tag}/{name}.s"] = (folder/"Sources"/(name+".s")).read_bytes()
        require((folder/"Sources/OBJECTS.txt").read_bytes() == table.encode(), tag)
        files[f"Sources/{tag}/OBJECTS.txt"] = table.encode()
        for flag, program in [("IMAGE", app)] + ([("TABLE", "Byte-Table")] if tag == "Link" else []):
            raw = (folder/(program+".exe")).read_bytes()
            require(raw == (folder/"Native"/(program+".exe")).read_bytes(), tag)
            pin = (digest(raw)+"\n").encode()
            require(pin == (folder/"Sources"/(flag+".txt")).read_bytes(), program)
            files[f"Sources/{tag}/{flag}.txt"] = pin
            files[f"Windows/{program}.exe"] = raw
    for name in GROUPS:
        symbol = example(name)
        cmd = [compiler/"lean-c-scalar.exe", "--asm", symbol, reference/"Mathlib/Data/UInt.c"]
        files[f"Selected/Windows/{name}.s"] = subprocess.check_output(cmd, timeout=30)
        files[f"Selected/Linux/{name}.s"] = (linux/(name+".s")).read_bytes()
    for name in ["lean", "lean-c-scalar", "lean-link-scalar", "lean-object-scalar",
                 "lean-assemble-scalar", "byte-table"]:
        raw = (linux/name).read_bytes()
        require(raw.startswith(b"\x7fELF\x02\x01") and raw[16:20] == b"\x02\0\x3e\0", name)
        files["Linux/"+name] = raw
    for name in ["Link.s", "Table.s"]:
        files["Sources/Linux/"+name] = (linux/name).read_bytes()
    with tempfile.TemporaryDirectory() as folder:
        for k, data in files.items():
            if k.startswith("Windows/"):
                (Path(folder)/Path(k).name).write_bytes(data)
        report = audit.audit(Path(folder))
        require(report.count("\nPASS\t") == 7, "Windows programs")
        files["Windows/Win7-PE.txt"] = report.replace("\n", "\r\n").encode()
    files["Demo.html"] = build(files)
    files["SHA256SUMS.txt"] = "".join(f"{digest(v)}  {k}\n" for k, v in sorted(files.items())).encode()
    return files


def package(files, output):
    require(output.suffix.lower() == ".zip" and not os.path.lexists(output), "use a new ZIP")
    with zipfile.ZipFile(output, "x") as z:
        for k, data in sorted(files.items()):
            entry = zipfile.ZipInfo(NAME + "/" + k)
            entry.create_system = 3
            executable = k.startswith("Linux/") or k.endswith((".sh", ".exe"))
            entry.external_attr = (0o100755 if executable else 0o100644) << 16
            z.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(output) as z:
        require(len(z.infolist()) == len(files), "wrong member count")
        for k, data in files.items():
            require(z.read(NAME+"/"+k) == data, k)
    print("Verified", len(files), "files", digest(output.read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for flag in ("compiler", "linker", "tools", "linux", "reference", "module", "license", "out"):
        p.add_argument("--"+flag, type=Path, required=True)
    a = p.parse_args()
    package(collect(a.compiler, a.linker, a.tools, a.linux, a.reference, a.module, a.license), a.out)
