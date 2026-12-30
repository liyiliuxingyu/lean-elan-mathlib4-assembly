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

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(ROOT/"windows"))
from check_scalar import require
from adder_page import build, answers, GROUPS
import audit
from build_add8 import C_HASH, example

NAME = "LeanAsm-Add8"
FIXED = {
    "Mathlib/Data/Bool/Basic.lean": "a2c879c2ca1aba6a55a6729d75e44a69bb9736f1fdea9c025b9e7108d441aece",
    "input.c": C_HASH,
    "Compile.json": "ee6f24cfec840617d681fe4cd5352ee173e0b1801df26c4682349ba4dda06b25",
    "Mathlib-LICENSE": "b40930bbcf80744c86c46a12bc9da056641d722716c378f5659b9e555ef833e1",
    "Module/Windows/Direct.o": "d340a77157a120e62540116615d275c8a62b924072b7873532d4ea5703597b4c",
    "Module/Linux/Direct.o": "43a054aa97f1e3e694d40bb3df1cf057a7dffadd214ee3b04ebc420c9e8dd850",
}


def digest(data):
    return sha256(data).hexdigest()


def crlf(path):
    return path.read_text(encoding="utf-8").replace("\n", "\r\n").encode()


def collect(compiler, linker, tools, linux, reference, module, license_file):
    files = {"LICENSE": (ROOT/"LICENSE").read_bytes(), "Mathlib-LICENSE": license_file.read_bytes(),
             "README.txt": b"\xef\xbb\xbf"+crlf(HERE/"Guide.txt"),
             "Win7-Test.cmd": crlf(HERE/"Win7-Test.cmd"), "Full.cmd": crlf(HERE/"Full.cmd"),
             "input.c": (reference/"Mathlib/Data/Bool/Basic.c").read_bytes()}
    for k in ["Compile.json", "Mathlib/Data/Bool/Basic.lean", "Expected.txt"]:
        files[k] = (reference/k).read_bytes()
    for k in ["Oracle.lean", "Entry.s", "Reference.s", "Test-Add8.sh"]:
        files[k] = (HERE/k).read_text(encoding="utf-8").encode()
    files["Scalar.ld"] = (HERE.parent/"Scalar.ld").read_text(encoding="utf-8").encode()
    require(files["Expected.txt"] == b"".join(answers()), "Lean output")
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
        ("Compiler", compiler, "lean-c-flow", ["system", "main", "uint64-compiler"]),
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
        for flag, program in [("IMAGE", app)] + ([("ADD8", "Add8")] if tag == "Link" else []):
            raw = (folder/(program+".exe")).read_bytes()
            require(raw == (folder/"Native"/(program+".exe")).read_bytes(), tag)
            pin = (digest(raw)+"\n").encode()
            require(pin == (folder/"Sources"/(flag+".txt")).read_bytes(), program)
            files[f"Sources/{tag}/{flag}.txt"] = pin
            files[f"Windows/{program}.exe"] = raw
    for name in GROUPS:
        symbol = example(name)
        cmd = [compiler/"lean-c-flow.exe", "--asm", symbol, reference/"Mathlib/Data/Bool/Basic.c"]
        files[f"Selected/Windows/{name}.s"] = subprocess.check_output(cmd, timeout=30)
        files[f"Selected/Linux/{name}.s"] = (linux/(name+".s")).read_bytes()
    for name in ["lean", "lean-c-flow", "lean-link-scalar", "lean-object-scalar",
                 "lean-assemble-scalar", "add8"]:
        raw = (linux/name).read_bytes()
        require(raw.startswith(b"\x7fELF\x02\x01") and raw[16:20] == b"\x02\0\x3e\0", name)
        files["Linux/"+name] = raw
    for name in ["Link.s", "Entry.s"]:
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
