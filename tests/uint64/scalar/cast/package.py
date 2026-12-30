#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Collect the pinned DepRewrite module, native compilers and both complete object paths."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(ROOT/"windows"))
from check_tags import TARGET
from check_scalar import require
import audit

NAME = "LeanAsm-Cast"
FIXED = {
    "DepRewrite.json": "20167d553cc06b30c7ec391b93d220e9a72edeffaaced0146661ef02b1b82316",
    "Expected.txt": "bbf1b37ad03026bfa08c99f9292087ac16103ae0b8e6eab106c7fcb038c22cc7",
    "Mathlib/Tactic/DepRewrite.lean": "c676523b79cf2284a771e0b7dba3e560764f44f36c0625298d137760153c7a95",
    "Mathlib/Tactic/DepRewrite.c": "e88081be31eb89c32a467e56cf6635d3d9048adfc6bab5146884d6e6326dfc8a",
    "Mathlib-LICENSE": "b40930bbcf80744c86c46a12bc9da056641d722716c378f5659b9e555ef833e1",
    "Lean-LICENSE": "e872b4a399a9cd078babf679143a42d6277bc1ee152b6e286ea95b4cee8e227f",
    "Lean-LICENSES": "a064cac877128fb0ff3ce1caa858eb3a9ef57755885c5a7689642bbacaef0017",
    "ModuleObjects.json": "601b7ac2270669f829e1352bb85c35276bf6ff04f3ea7bd811f398993b91d4b5",
    "target.h": "263baabb1c835e6edea61270d393271330b97bf6da7df7b9fb8a63e436e4af0f"
}



def digest(data):
    return sha256(data).hexdigest()


def crlf(p):
    return p.read_text(encoding="utf-8").replace("\n", "\r\n").encode()


def collect(a):
    files = {
        "LICENSE": (ROOT/"LICENSE").read_bytes(),
        "Mathlib-LICENSE": a.mathlib_license.read_bytes(),
        "Lean-LICENSE": (a.lean_notices/"LICENSE").read_bytes(),
        "Lean-LICENSES": (a.lean_notices/"LICENSES").read_bytes(),
        "README.txt": b"\xef\xbb\xbf"+crlf(HERE/"Guide.txt"),
        "Win7-Test.cmd": crlf(ROOT/"windows/Cast-Test.cmd"),
        "Full.cmd": crlf(ROOT/"windows/Cast-Full.cmd"),
        "Test-Cast.sh": (ROOT/"linux/Cast-Test.sh").read_bytes().replace(b"\r\n", b"\n"),
        "Expected/0.txt": b"0\n", "Expected/1.txt": b"1\n",
        "ModuleObjects.json": (a.modules/"ModuleObjects.json").read_bytes(),
        "target.h": (a.modules/"Linux/DepRewrite/target.h").read_bytes(),
    }
    files["Expected.txt"] = (a.reference/"Check.out").read_bytes()
    files["Expected/Rows-CRLF.txt"] = files["Expected.txt"].replace(b"\n", b"\r\n")
    files["Oracle.lean"] = (HERE/"Oracle.lean").read_bytes().replace(b"\r\n", b"\n")
    require((a.reference/"Oracle.lean").read_bytes() == files["Oracle.lean"], "wrong oracle")
    for k in ["DepRewrite.json", "Mathlib/Tactic/DepRewrite.lean", "Mathlib/Tactic/DepRewrite.c"]:
        files[k] = (a.reference/k).read_bytes()
    for k, pin in FIXED.items():
        require(digest(files[k]) == pin, "wrong reference", k)
    require(TARGET.encode() in files["Mathlib/Tactic/DepRewrite.c"], "missing comparison")
    for item in json.loads(files["ModuleObjects.json"]):
        key = item["target"] + "/" + item["module"].split(".")[-1]
        for file, h in item["sha256"].items():
            data = (a.modules/key/file).read_bytes()
            require(len(data) == item["bytes"][file] and digest(data) == h, key, file)
            files[f"Modules/{key}/{file}"] = data
        for file in ("Rebuilt.o", "FromCompiler.o"):
            require((a.modules/key/file).read_bytes() == files[f"Modules/{key}/Direct.o"], key, file)
    for name in ["lean-assemble", "lean-object", "lean-link"]:
        files[f"Windows/{name}.exe"] = (a.tools/(name+".exe")).read_bytes()
    files["Windows/lean.exe"] = a.driver.read_bytes()
    files["Linux/lean"] = a.elf_driver.read_bytes()
    files["Linux/lean-c-tags"] = (a.linux/"lean-c-tags").read_bytes()
    target = (a.compiler/"lean-c-tags.exe").read_bytes()
    require((a.compiler/"Native/lean-c-tags.exe").read_bytes() == target, "linker")
    files["Windows/lean-c-tags.exe"] = target
    manifest = ""
    for obj in ("system", "main", "uint64-compiler"):
        raw = (a.compiler/(obj+".o")).read_bytes()
        require((a.compiler/"Native"/(obj+".o")).read_bytes() == raw, obj, "object")
        files[f"Sources/{obj}.s"] = (a.compiler/"Sources"/(obj+".s")).read_bytes()
        manifest += f"{obj} {digest(raw)}\n"
    for key, expected in [("OBJECTS", manifest), ("IMAGE", digest(target)+"\n")]:
        data = (a.compiler/"Sources"/(key+".txt")).read_bytes()
        require(data == expected.encode(), key)
        files[f"Sources/{key}.txt"] = data
    win = a.windows/"m050"
    for host, folder in [("Windows", win), ("Linux", a.linux)]:
        files[f"Selected/{host}/CastMode.s"] = (folder/"Record.s").read_bytes()
        files[f"Selected/{host}/CastMode.o"] = (folder/"Direct.o").read_bytes()
    require((win/"Second.o").read_bytes() == (win/"Direct.o").read_bytes(), "changed COFF")
    require((win/"Linked.exe").read_bytes() == (win/"Native.exe").read_bytes(), "changed executable")
    files["Windows/CastMode.exe"] = (win/"Native.exe").read_bytes()
    files["Linux/CastMode"] = (a.linux/"Native.exe").read_bytes()
    with tempfile.TemporaryDirectory() as folder:
        for k, data in files.items():
            if k.startswith("Windows/"):
                (Path(folder)/Path(k).name).write_bytes(data)
            if k.startswith("Linux/"):
                # GNU ld emits ET_EXEC for the tools. The in-tree program
                # writer emits a static position-independent ET_DYN image.
                kind = 3 if Path(k).name == 'CastMode' else 2
                require(data.startswith(b"\x7fELF\x02\x01\x01") and
                        data[16:20] == bytes((kind, 0, 62, 0)), k)
        report = audit.audit(Path(folder))
        require(report.count("\nPASS\t") == 6, "Windows executable count")
        files["Windows/Win7-PE.txt"] = report.replace("\n", "\r\n").encode()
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
    for flag in ("compiler", "tools", "driver", "elf-driver", "windows", "linux", "modules",
                 "reference", "lean-notices", "mathlib-license", "out"):
        p.add_argument("--"+flag, type=Path, required=True)
    args = p.parse_args()
    package(collect(args), args.out)
