#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Collect the pinned UnicodeLinter module, native compilers and both complete object paths."""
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
from build_chars import NAMES
from check_scanner import model, read_rows
from check_scalar import require
import audit

NAME = "LeanAsm-MathChars"
FIXED = {
    "Mathlib/Tactic/Linter/TextBased/UnicodeLinter.lean": "27ce4bbdd95bea2988a804add6c6bf528012abee96eef6643a4ffb8fc0c0e901",
    "Mathlib/Tactic/Linter/TextBased/UnicodeLinter.c": "0b541c5ff6ee26a5d4bd9baf172c1b77f7502b32cba006bb6f49dae2a8d7b39a",
    "UnicodeLinter.json": "6017189d44e3662addc2aeb2c5ea9b5a64d0eea562a5f92e989bdded0e4b346a",
    "Oracle.lean": "e9f9f0b2298b7016932710f907150caed22edca798749b7afdf3a46b03f864a6",
    "Expected.txt": "c9310e78763f822f05eb1f2897908a631faa534b69d53db9ef76233bf89409ce",
    "Mathlib-LICENSE": "b40930bbcf80744c86c46a12bc9da056641d722716c378f5659b9e555ef833e1",
    "Lean-LICENSE": "e872b4a399a9cd078babf679143a42d6277bc1ee152b6e286ea95b4cee8e227f",
    "Lean-LICENSES": "a064cac877128fb0ff3ce1caa858eb3a9ef57755885c5a7689642bbacaef0017",
    "ModuleObjects.json": "3eafd25bd13c3da4d7a22729f582b87500dcab311632c32fa2b04f74705a46a2",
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
        "Win7-Test.cmd": crlf(ROOT/"windows/Chars-Test.cmd"),
        "Full.cmd": crlf(ROOT/"windows/Chars-Full.cmd"),
        "Test-Chars.sh": (ROOT/"linux/Chars-Test.sh").read_bytes().replace(b"\r\n", b"\n"),
        "ModuleObjects.json": (a.modules/"ModuleObjects.json").read_bytes(),
        "target.h": (a.modules/"Linux/UnicodeLinter/target.h").read_bytes(),
    }
    table, rows = read_rows(HERE/"Expected.txt")
    files["Expected.txt"] = rows
    ranges = []
    for point, value in sorted(table.items()):
        if ranges and ranges[-1][1]+1 == point and ranges[-1][2] == value:
            ranges[-1][1] = point
        else:
            ranges.append([point, point, value])
    page = (HERE/"Inspect.html").read_text(encoding="utf-8")
    require(page.count("@@TABLE@@") == 1 and len(ranges) == 265, "browser table")
    files["Inspect.html"] = page.replace("@@TABLE@@", json.dumps(ranges, separators=(",", ":"))).encode()
    require(rows == (a.reference/"Check.out").read_bytes(), "different Lean result")
    example = "#check Nat\r\n-- 中 🙂\r\n"
    files["Example.lean"] = example.encode()
    rc, files["Example.txt"] = model(example, True, table)
    require(rc == 1, "bad example")
    files["Entry.s"] = (HERE/"Entry.s").read_bytes().replace(b"\r\n", b"\n")
    files["Oracle.lean"] = (HERE/"Oracle.lean").read_bytes().replace(b"\r\n", b"\n")
    require((a.reference/"Oracle.lean").read_bytes() == files["Oracle.lean"], "wrong oracle")
    for k, pin in FIXED.items():
        if k.startswith("Mathlib/") or k == "UnicodeLinter.json":
            files[k] = (a.reference/k).read_bytes()
        require(digest(files[k]) == pin, "wrong reference", k)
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
    for key in ("lean", "lean-c-chars", "lean-assemble-scalar", "lean-object-scalar", "lean-link-scalar", "mathchars"):
        files[f"Linux/{key}"] = (a.entry_linux/key).read_bytes()
    for key in ("Link", "Entry"):
        files[f"Sources/Linux/{key}.s"] = (a.entry_linux/(key+".s")).read_bytes()
    require(files["Linux/lean"] == a.elf_driver.read_bytes(), "Linux driver")
    require(files["Linux/lean-c-chars"] == (a.linux/"lean-c-chars").read_bytes(), "Linux compiler")
    require((a.entry_linux/"work/actual.txt").read_bytes() == rows, "Linux answers")
    for label, folder, program, objects in (
            ("Compiler", a.compiler, "lean-c-chars", ("system", "main", "uint64-compiler", "sha256")),
            ("Link", a.entry_windows, "lean-link-scalar", ("linker", "sha256", "entry"))):
        target = (folder/(program+".exe")).read_bytes()
        require((folder/"Native"/(program+".exe")).read_bytes() == target, "linker", label)
        files[f"Windows/{program}.exe"] = target
        manifest = ""
        for obj in objects:
            obj_bytes = (folder/(obj+".o")).read_bytes()
            require((folder/"Native"/(obj+".o")).read_bytes() == obj_bytes, obj)
            files[f"Sources/{label}/{obj}.s"] = (folder/"Sources"/(obj+".s")).read_bytes()
            manifest += f"{obj} {digest(obj_bytes)}\n"
        for key, text in [("OBJECTS", manifest), ("IMAGE", digest(target)+"\n")]:
            data = (folder/"Sources"/(key+".txt")).read_bytes()
            require(data == text.encode(), label, key)
            files[f"Sources/{label}/{key}.txt"] = data
    exe = (a.entry_windows/"MathChars.exe").read_bytes()
    require(exe == (a.entry_windows/"Native/MathChars.exe").read_bytes(), "scanner")
    files["Windows/MathChars.exe"] = exe
    files["Sources/Link/CHARS.txt"] = (digest(exe)+"\n").encode()
    require(files["Sources/Link/CHARS.txt"] == (a.entry_windows/"Sources/CHARS.txt").read_bytes(), "hash")
    for i, name in enumerate(NAMES):
        win = a.windows/"Original"/f"P{i}"
        for ext, key in ((".o", "Direct.o"), (".s", "Record.s")):
            files[f"Selected/Windows/{name}{ext}"] = (win/key).read_bytes()
            files[f"Selected/Linux/{name}{ext}"] = (a.linux/f"P{i}{ext}").read_bytes()
        require((win/"Second.o").read_bytes() == (win/"Direct.o").read_bytes()
                == (a.entry_windows/(name+".o")).read_bytes(), name, "COFF")
        require((win/"Linked.exe").read_bytes() == (win/"Native.exe").read_bytes(), name, "PE")
    with tempfile.TemporaryDirectory() as folder:
        for k, data in files.items():
            if k.startswith("Windows/"):
                (Path(folder)/Path(k).name).write_bytes(data)
            if k.startswith("Linux/"):
                kind = 2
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
                 "entry-windows", "entry-linux", "reference", "lean-notices", "mathlib-license", "out"):
        p.add_argument("--"+flag, type=Path, required=True)
    args = p.parse_args()
    package(collect(args), args.out)
