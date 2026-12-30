#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Collect pinned Lean C modules, native compilers and both complete object paths."""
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
from check_pairs import CASES, prepare
from check_scalar import require
import audit

NAME = "LeanAsm-Pairs"
FIXED = {
    "DefEqAbuse.json": "716800c703a8a19442f464bb150dbbe64e717411447062833aa1c4826186318e",
    "Defs.json": "72ee91f18c922f2e282f8325d1fa145134d89a2fc523071304f73d1cbe75cef8",
    "Inputs.json": "b11d477de7a93fe626c418c8ab11d93f249ab2d224b971f4ed79ec6bc1f0f960",
    "SignVariations.json": "4bf9326c5d4a16c4419b02daac76a10ebd6ff686c6b29f8757e75080f3519528",
    "Mathlib-LICENSE": "b40930bbcf80744c86c46a12bc9da056641d722716c378f5659b9e555ef833e1",
    "Lean-LICENSE": "e872b4a399a9cd078babf679143a42d6277bc1ee152b6e286ea95b4cee8e227f",
    "Lean-LICENSES": "a064cac877128fb0ff3ce1caa858eb3a9ef57755885c5a7689642bbacaef0017",
    "ModuleObjects.json": "7407ff7d95d8ee36fd7af73a976c81eb8aab00da20557c9b3d3a3dcf5b6eb5a5",
    "target.h": "263baabb1c835e6edea61270d393271330b97bf6da7df7b9fb8a63e436e4af0f"
}
LABELS = ("TraceFailure", "TraceSuccess", "Different", "Nonzero")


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
        "Win7-Test.cmd": crlf(ROOT/"windows/Pairs-Test.cmd"),
        "Full.cmd": crlf(ROOT/"windows/Pairs-Full.cmd"),
        "Test-Pairs.sh": (ROOT/"linux/Pairs-Test.sh").read_bytes().replace(b"\r\n", b"\n"),
        "Expected/0.txt": b"0\n", "Expected/1.txt": b"1\n",
        "ModuleObjects.json": (a.modules/"ModuleObjects.json").read_bytes(),
        "target.h": (a.modules/"Linux/Message/target.h").read_bytes(),
    }
    for k in ["Inputs", "DefEqAbuse", "Defs", "SignVariations"]:
        files[k+".json"] = (a.reference/(k+".json")).read_bytes()
    for k, pin in FIXED.items():
        require(digest(files[k]) == pin, "wrong reference", k)
    for spec in json.loads(files["Inputs.json"]):
        name = spec["module"].replace(".", "/")
        for ext, key in [(".c", "c_sha256"), (".lean", "source_sha256")]:
            data = (a.reference/(name+ext)).read_bytes()
            require(digest(data) == spec[key], name, ext)
            files[name+ext] = data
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
    files["Linux/lean-c-pair"] = (a.linux/"lean-c-pair").read_bytes()
    target = (a.compiler/"lean-c-pair.exe").read_bytes()
    require((a.compiler/"Native/lean-c-pair.exe").read_bytes() == target, "linker")
    files["Windows/lean-c-pair.exe"] = target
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
    text = "example\tindex\texport\tcaller\tprovider\n"
    rows, providers, _ = prepare([a.reference])
    for row, label, (n, provider, _) in zip(rows, LABELS, CASES, strict=True):
        text += f"{label}\t{n}\t{row['name']}\t{row['module']}\t{providers[provider]['module']}\n"
        win, linux = a.windows/f"m{n:03}", a.linux/f"m{n:03}"
        for host, folder, name in [("Windows", win, "Record.s"), ("Linux", linux, "Code.s")]:
            files[f"Selected/{host}/{label}.s"] = (folder/name).read_bytes()
            files[f"Selected/{host}/{label}.o"] = (folder/"Direct.o").read_bytes()
        require((win/"Second.o").read_bytes() == (win/"Direct.o").read_bytes(), label)
        require((win/"Linked.exe").read_bytes() == (win/"Native.exe").read_bytes(), label)
        files[f"Windows/{label}.exe"] = (win/"Native.exe").read_bytes()
        files[f"Linux/{label}"] = (linux/"Program").read_bytes()
    files["Cases.tsv"] = text.encode()
    with tempfile.TemporaryDirectory() as folder:
        for k, data in files.items():
            if k.startswith("Windows/"):
                (Path(folder)/Path(k).name).write_bytes(data)
            if k.startswith("Linux/"):
                # GNU ld emits ET_EXEC for the tools. The in-tree program
                # writer emits a static position-independent ET_DYN image.
                kind = 3 if Path(k).name in LABELS else 2
                require(data.startswith(b"\x7fELF\x02\x01\x01") and
                        data[16:20] == bytes((kind, 0, 62, 0)), k)
        report = audit.audit(Path(folder))
        require(report.count("\nPASS\t") == 9, "Windows executable count")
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
