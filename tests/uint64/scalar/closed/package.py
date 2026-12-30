#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Collect the pinned Lean comparator and JSX modules, native compilers and both complete object paths."""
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
from check_scalar import require
import audit

NAME = "LeanAsm-Closed"
FIXED = {
    "Mathlib-LICENSE": "b40930bbcf80744c86c46a12bc9da056641d722716c378f5659b9e555ef833e1",
    "ProofWidgets-LICENSE": "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4",
    "Lean-LICENSE": "e872b4a399a9cd078babf679143a42d6277bc1ee152b6e286ea95b4cee8e227f",
    "Lean-LICENSES": "a064cac877128fb0ff3ce1caa858eb3a9ef57755885c5a7689642bbacaef0017",
    "Expected.txt": "e574d7f0ab2805930418e64e2f4dfe841dc4dd647ff91161d375c9e54503bcf0",
    "Oracle.lean": "21cc2b7ba3cadaf12d2f1efb42a4b73fa740bf609b82da56eac4942ba10577f2",
    "Inputs.json": "0ec8a057fcebc028b70f0c4bc777a15276e2bd5c30b720306e3d9ce1f422be4b",
    "ModuleObjects.json": "35db51c537f28d20ef480244d1ee8e7ca31e4c77dd3162e46bdafc67e2fad689",
    "target.h": "263baabb1c835e6edea61270d393271330b97bf6da7df7b9fb8a63e436e4af0f",
    "Defs.json": "72ee91f18c922f2e282f8325d1fa145134d89a2fc523071304f73d1cbe75cef8",
    "Mathlib/Basic/Sign/Defs.lean": "ae1ddff1aed0af06a3a0d53a12e64f3424f1974a702f6e77c74f8656861153fc",
    "Mathlib/Basic/Sign/Defs.c": "6eea57e66b76e945d4a07af3903e9ed7c4a7e3345e7939a8507ea156b660106f",
    "Jsx.json": "2956e2ee8738324541e5f6612f33c488172d94e279c0718b1a6bd73601a332d7",
    "ProofWidgets/Data/Html/Jsx.lean": "69dd7d607747ced7130756d6bd1100656fcd22171c1e852aa3164c4f55811658",
    "ProofWidgets/Data/Html/Jsx.c": "daf9bdab5de60dbaf593d22888be2bc2ed31763817a02d2c50851a17f9dc09e7",
    "PartialOrder.json": "245dfee89e91e8bae6fa1d6842cc997aa2a11c75806d5f27991ad0a73e1dc8c5",
    "Mathlib/Order/Defs/PartialOrder.lean": "5c9094489658233ff4fe56b936edb0d9e57af2edc6358e2ec35dc4d75733604f",
    "Mathlib/Order/Defs/PartialOrder.c": "e874c29655e64c1e474d288c03898ae6657541807ca0875ce5c3d6299435cf3f"
}


def digest(data):
    return sha256(data).hexdigest()


def crlf(p):
    return p.read_text(encoding="utf-8").replace("\n", "\r\n").encode()


def collect(a):
    files = {
        "LICENSE": (ROOT/"LICENSE").read_bytes(),
        "Mathlib-LICENSE": a.mathlib_license.read_bytes(),
        "ProofWidgets-LICENSE": a.proofwidgets_license.read_bytes(),
        "Lean-LICENSE": (a.lean_notices/"LICENSE").read_bytes(),
        "Lean-LICENSES": (a.lean_notices/"LICENSES").read_bytes(),
        "README.txt": b"\xef\xbb\xbf"+crlf(HERE/"Guide.txt"),
        "Win7-Test.cmd": crlf(ROOT/"windows/Closed-Test.cmd"),
        "Full.cmd": crlf(ROOT/"windows/Closed-Full.cmd"),
        "Test-Closed.sh": (ROOT/"linux/Closed-Test.sh").read_bytes().replace(b"\r\n", b"\n"),
        "ModuleObjects.json": (a.modules/"ModuleObjects.json").read_bytes(),
        "target.h": (a.modules/"Linux/Jsx/target.h").read_bytes(),
    }
    files["Expected.txt"] = (a.reference/"Check.out").read_bytes()
    files["Inputs.json"] = (a.reference/"Inputs.json").read_bytes()
    files["Oracle.lean"] = (HERE/"Oracle.lean").read_bytes().replace(b"\r\n", b"\n")
    require((a.reference/"Oracle.lean").read_bytes() == files["Oracle.lean"], "wrong oracle")
    for k, pin in FIXED.items():
        if k.startswith(("Mathlib/", "ProofWidgets/")) or k in ("Defs.json", "Jsx.json", "PartialOrder.json"):
            files[k] = (a.reference/k).read_bytes()
        require(digest(files[k]) == pin, "wrong reference", k)
    require(all(all(i["sdk_equal"].values()) for i in json.loads(files["Inputs.json"])), "SDK mismatch")
    lines = files["Expected.txt"].splitlines(keepends=True)
    require(len(lines) == 15 and lines[-1] == b"total 1112064 5\n", "wrong Lean output")
    cases = (b"".join(lines[:-1])+b"0 1\n32 1\n47 1\n65 1\n945 1\n1114111 1\n4294967295 1\n4294967332 0\n")
    files["Expected/Cases.txt"] = cases
    files["Expected/Cases-CRLF.txt"] = cases.replace(b"\n", b"\r\n")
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
    files["Linux/lean-c-closed"] = (a.linux/"lean-c-closed").read_bytes()
    target = (a.compiler/"lean-c-closed.exe").read_bytes()
    require((a.compiler/"Native/lean-c-closed.exe").read_bytes() == target, "linker")
    files["Windows/lean-c-closed.exe"] = target
    manifest = ""
    for obj in ("system", "main", "uint64-compiler", "sha256"):
        raw = (a.compiler/(obj+".o")).read_bytes()
        require((a.compiler/"Native"/(obj+".o")).read_bytes() == raw, obj, "object")
        files[f"Sources/{obj}.s"] = (a.compiler/"Sources"/(obj+".s")).read_bytes()
        manifest += f"{obj} {digest(raw)}\n"
    for key, text in [("OBJECTS", manifest), ("IMAGE", digest(target)+"\n")]:
        data = (a.compiler/"Sources"/(key+".txt")).read_bytes()
        require(data == text.encode(), key)
        files[f"Sources/{key}.txt"] = data
    for i, name in enumerate(("SignCmp", "JsxChar")):
        win = a.windows/f"P{i}"
        for suffix, file in [(".s", "Record.s"), (".o", "Direct.o")]:
            files[f"Selected/Windows/{name}{suffix}"] = (win/file).read_bytes()
            files[f"Selected/Linux/{name}{suffix}"] = (a.linux/(f"P{i}"+suffix)).read_bytes()
        require((win/"Second.o").read_bytes() == (win/"Direct.o").read_bytes(), "changed COFF")
        require((win/"Linked.exe").read_bytes() == (win/"Native.exe").read_bytes(), "changed executable")
        files[f"Windows/{name}.exe"] = (win/"Native.exe").read_bytes()
        files[f"Linux/{name}"] = (a.linux/f"P{i}").read_bytes()
    with tempfile.TemporaryDirectory() as folder:
        for k, data in files.items():
            if k.startswith("Windows/"):
                (Path(folder)/Path(k).name).write_bytes(data)
            if k.startswith("Linux/"):
                # GNU ld emits ET_EXEC for the tools. The in-tree program
                # writer emits a static position-independent ET_DYN image.
                kind = 3 if Path(k).name in ("SignCmp", "JsxChar") else 2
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
                 "reference", "lean-notices", "mathlib-license", "proofwidgets-license", "out"):
        p.add_argument("--"+flag, type=Path, required=True)
    args = p.parse_args()
    package(collect(args), args.out)
