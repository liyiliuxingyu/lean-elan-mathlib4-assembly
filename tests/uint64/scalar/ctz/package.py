#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Collect the pinned Batteries.Data.Float.Basic module, native compilers and both complete object paths."""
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
from check_ctz import expected
from check_scalar import require
import audit

NAME = "LeanAsm-Ctz"
FIXED = {
    "Basic.json": "3d1e001486136921619f46393af0bf837c9f382b903d152606876d4f436627f6",
    "Oracle.lean": "cf5cd977863ec12119e322d09520ad8e2edcc0f68cbd46cff26f327043e31ee7",
    "Batteries/Data/Float/Basic.lean": "914790f6113c03bc93a1fc38e8bfb0aede796b3826a7c6f5c2c0eb734c061828",
    "Batteries/Data/Float/Basic.c": "89806e72c702336ea523e7d38c1e05b90014be6e537530e29c5afb668a47b645",
    "Offline/even.lrat": "cbe8f5f962b1a1308b82cee2413eb26c1a7aadc0cb52d4773a5f7c1ab7f2e45d",
    "Offline/hot_zero.lrat": "96411597b22c01dcfa5b81392b478137deaee181c004607e12ee63b5806490f3",
    "Offline/maskAdd.lrat": "8cd7608dabe9d3657bb3270cd5a679a5b006f753f4eaf378ab90e9f7dc279370",
    "Offline/odd.lrat": "41c6028a0520a63c1f00bf1f718920a06a908219695399b1ca0fefb959975535",
    "Offline/Oracle.lean": "b6399deaff0d91228b0518879843e1606c9e9e7e0d9c7dfc7a1f9776185657fc",
    "Offline/progress.lrat": "e568b12704be83439632103a4ccadbe6a9d4907c36f61c595a679bcbdd58c7c7",
    "Offline/shorten.lrat": "f7bc124e012904a652704e8605fff57126101b759d14b0ca7a3eebeb64abf1f0",
    "Expected.txt": "7643176b5094404249be7181f1654a70a9ad058c7707a114b91fb8d10c0d9092",
    "Batteries-LICENSE": "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4",
    "Lean-LICENSE": "e872b4a399a9cd078babf679143a42d6277bc1ee152b6e286ea95b4cee8e227f",
    "Lean-LICENSES": "a064cac877128fb0ff3ce1caa858eb3a9ef57755885c5a7689642bbacaef0017",
    "ModuleObjects.json": "2a55b147b2a0e9f288b97399311f4e80eb4b001ee4037e236da539bee797e1ad",
    "target.h": "263baabb1c835e6edea61270d393271330b97bf6da7df7b9fb8a63e436e4af0f"
}



def digest(data):
    return sha256(data).hexdigest()


def crlf(p):
    return p.read_text(encoding="utf-8").replace("\n", "\r\n").encode()


def collect(a):
    files = {
        "LICENSE": (ROOT/"LICENSE").read_bytes(),
        "Batteries-LICENSE": a.batteries_license.read_bytes(),
        "Lean-LICENSE": (a.lean_notices/"LICENSE").read_bytes(),
        "Lean-LICENSES": (a.lean_notices/"LICENSES").read_bytes(),
        "README.txt": b"\xef\xbb\xbf"+crlf(HERE/"Guide.txt"),
        "Win7-Test.cmd": crlf(ROOT/"windows/Ctz-Test.cmd"),
        "Full.cmd": crlf(ROOT/"windows/Ctz-Full.cmd"),
        "Test-Ctz.sh": (ROOT/"linux/Ctz-Test.sh").read_bytes().replace(b"\r\n", b"\n"),
        "ModuleObjects.json": (a.modules/"ModuleObjects.json").read_bytes(),
        "target.h": (a.modules/"Linux/Basic/target.h").read_bytes(),
    }
    files["Expected.txt"] = (a.reference/"Rows.txt").read_bytes()
    files["Expected/Rows-CRLF.txt"] = files["Expected.txt"].replace(b"\n", b"\r\n")
    files["Oracle.lean"] = (HERE/"Oracle.lean").read_bytes().replace(b"\r\n", b"\n")
    require((a.reference/"Oracle.lean").read_bytes() == files["Oracle.lean"], "wrong oracle")
    rows = []
    for width in (32, 64):
        for v, c in ((0, 0), (1, 254), (8, 255), (96, 0), (1 << 31, 225),
                     (1 << 32, 1), (1 << 63, 255), ((1 << 64)-1, 256)):
            rows.append(f"{width} {v} {c} {expected(width, v, c, 1)}\n")
    files["Examples.txt"] = "".join(rows).encode()
    files["Expected/Examples-CRLF.txt"] = files["Examples.txt"].replace(b"\n", b"\r\n")
    for k, pin in FIXED.items():
        if k.startswith(("Offline/", "Batteries/")) or k == "Basic.json":
            files[k] = (a.reference/k).read_bytes()
        require(digest(files[k]) == pin, "wrong reference", k)
    offline = files["Oracle.lean"]
    for key in ("hot_zero", "odd", "even", "progress", "shorten", "maskAdd"):
        offline = offline.replace(b"bv_decide", f'bv_check "{key}.lrat"'.encode(), 1)
    require(offline == files["Offline/Oracle.lean"], "replay diverges from proof source")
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
    files["Linux/lean-c-ctz"] = (a.linux/"lean-c-ctz").read_bytes()
    target = (a.compiler/"lean-c-ctz.exe").read_bytes()
    require((a.compiler/"Native/lean-c-ctz.exe").read_bytes() == target, "linker")
    files["Windows/lean-c-ctz.exe"] = target
    manifest = ""
    for obj in ("system", "main", "uint64-compiler"):
        raw = (a.compiler/(obj+".o")).read_bytes()
        require((a.compiler/"Native"/(obj+".o")).read_bytes() == raw, obj, "object")
        files[f"Sources/{obj}.s"] = (a.compiler/"Sources"/(obj+".s")).read_bytes()
        manifest += f"{obj} {digest(raw)}\n"
    for key, text in [("OBJECTS", manifest), ("IMAGE", digest(target)+"\n")]:
        data = (a.compiler/"Sources"/(key+".txt")).read_bytes()
        require(data == text.encode(), key)
        files[f"Sources/{key}.txt"] = data
    for width in ("64", "32"):
        name = "Ctz" + width
        win = a.windows/("W" + width)
        for suffix, file in [(".s", "Record.s"), (".o", "Direct.o")]:
            files[f"Selected/Windows/{name}{suffix}"] = (win/file).read_bytes()
            files[f"Selected/Linux/{name}{suffix}"] = (a.linux/(name+suffix)).read_bytes()
        require((win/"Second.o").read_bytes() == (win/"Direct.o").read_bytes(), "changed COFF")
        require((win/"Linked.exe").read_bytes() == (win/"Native.exe").read_bytes(), "changed executable")
        files[f"Windows/{name}.exe"] = (win/"Native.exe").read_bytes()
        files[f"Linux/{name}"] = (a.linux/name).read_bytes()
    with tempfile.TemporaryDirectory() as folder:
        for k, data in files.items():
            if k.startswith("Windows/"):
                (Path(folder)/Path(k).name).write_bytes(data)
            if k.startswith("Linux/"):
                # GNU ld emits ET_EXEC for the tools. The in-tree program
                # writer emits a static position-independent ET_DYN image.
                kind = 3 if Path(k).name in ("Ctz32", "Ctz64") else 2
                require(data.startswith(b"\x7fELF\x02\x01\x01") and
                        data[16:20] == bytes((kind, 0, 62, 0)), k)
        report = audit.audit(Path(folder))
        require(report.count("\nPASS\t") == 7, "Windows executable count")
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
                 "reference", "lean-notices", "batteries-license", "out"):
        p.add_argument("--"+flag, type=Path, required=True)
    args = p.parse_args()
    package(collect(args), args.out)
