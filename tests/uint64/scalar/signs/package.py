#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Package the standalone assembly example with the original Lean oracle."""
import argparse
import hashlib
from itertools import product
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

NAME = "LeanAsm-Signs"
PAIRS = "64d5c6e66e8b868df5b9429d594046d26839960f82c0b33d64ffa3fd0857df88"
ORACLE = "12b0e4ada3c6a57070412adc1887f63bbb5c64f266fd5d60fe64369a2ecc9f74"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def crlf(p):
    return p.read_text(encoding="utf-8").replace("\n", "\r\n").encode()


def oracle(data):
    require(digest(data) == ORACLE, "different oracle")
    table = []
    for seq in map("".join, product("0-+", repeat=8)):
        kept = seq.replace("0", "")
        table.append(sum(a != b for a, b in zip(kept, kept[1:])))
    lines = data.decode("ascii").splitlines()
    require(len(lines) == len(table) == 6561, "incomplete table")
    for seq, score, row in zip(map("".join, product("0-+", repeat=8)), table, lines):
        require(row == f"{seq} {score}", "wrong answer", seq)
    return "".join(map(str, table))


def collect(pairs, win, linux, expected):
    require(digest(pairs.read_bytes()) == PAIRS, "wrong cross-module ZIP")
    files = {"README.txt": b"\xef\xbb\xbf" + crlf(HERE/"Guide.txt"),
             "Full.cmd": crlf(HERE/"Full.cmd"), "Win7-Test.cmd": crlf(HERE/"Win7-Test.cmd"),
             "Expected.txt": expected.read_bytes(),
             "Trace.txt": b"input    +0-++-\nnonzero  +-++-\nruns     +-+-\nchanges  3\n"}
    for name in ("Oracle.lean", "Entry.s", "Reference.s", "Test-Signs.sh"):
        files[name] = (HERE/name).read_bytes().replace(b"\r\n", b"\n")
    template = (HERE/"Signs.html").read_text(encoding="utf-8")
    require(template.count("@@TABLE@@") == 1, "missing table location")
    files["Demo.html"] = template.replace("@@TABLE@@", oracle(files["Expected.txt"])).encode()
    require(files["Expected.txt"] == (linux/"work/original.txt").read_bytes() ==
            (linux/"work/actual.txt").read_bytes(), "Linux comparison")
    with zipfile.ZipFile(pairs) as z:
        keys = ["LICENSE", "Lean-LICENSE", "Lean-LICENSES", "Mathlib-LICENSE",
                "Defs.json", "SignVariations.json"]
        for key in ("Mathlib/Basic/Sign/Defs", "Mathlib/Data/List/SignVariations"):
            keys.extend([key+".lean", key+".c"])
        for name in ("lean", "lean-assemble", "lean-object", "lean-link", "lean-c-pair"):
            keys.append(f"Windows/{name}.exe")
        for k in keys:
            files[k] = z.read("LeanAsm-Pairs/"+k)
        for k in ["IMAGE.txt", "OBJECTS.txt", "system.s", "main.s", "uint64-compiler.s"]:
            files["Sources/Compiler/"+k] = z.read("LeanAsm-Pairs/Sources/"+k)
        for label in ("Different", "Nonzero"):
            for host, folder in (("Windows", win), ("Linux", linux/"work")):
                for ext in (".s", ".o"):
                    key = f"Selected/{host}/{label}{ext}"
                    files[key] = z.read("LeanAsm-Pairs/"+key)
                require((folder/(label+".o")).read_bytes() == files[f"Selected/{host}/{label}.o"], label)
            require((linux/(label+".s")).read_bytes() == files[f"Selected/Linux/{label}.s"], label)
        for name in ("lean", "lean-c-pair"):
            require((linux/name).read_bytes() == z.read("LeanAsm-Pairs/Linux/"+name), name)
    table = ""
    for name in ("linker", "sha256", "entry"):
        obj = (win/(name+".o")).read_bytes()
        require(obj == (win/"Native"/(name+".o")).read_bytes(), name)
        table += f"{name} {digest(obj)}\n"
        files[f"Sources/Link/{name}.s"] = (win/"Sources"/(name+".s")).read_bytes()
    require(table.encode() == (win/"Sources/OBJECTS.txt").read_bytes(), "object table")
    files["Sources/Link/OBJECTS.txt"] = table.encode()
    for app, pin in (("lean-link-scalar.exe", "IMAGE"), ("SignChanges.exe", "SIGNS")):
        data = (win/app).read_bytes()
        require(data == (win/"Native"/app).read_bytes(), app)
        files["Windows/"+app] = data
        want = (digest(data)+"\n").encode()
        require(want == (win/f"Sources/{pin}.txt").read_bytes(), app)
        files[f"Sources/Link/{pin}.txt"] = want
    for k in ("Link.s", "Entry.s"):
        files["Sources/Linux/"+k] = (linux/k).read_bytes()
    for k in ("lean", "lean-c-pair", "lean-link-scalar", "lean-assemble-scalar",
              "lean-object-scalar", "signs"):
        data = (linux/k).read_bytes()
        require(data.startswith(b"\x7fELF\x02\x01\x01") and data[16:20] == b"\x02\0\x3e\0", k)
        files["Linux/"+k] = data
    with tempfile.TemporaryDirectory() as folder:
        for k, data in files.items():
            if k.startswith("Windows/"):
                (Path(folder)/Path(k).name).write_bytes(data)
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
    for flag in ("pairs", "win", "linux", "expected", "out"):
        p.add_argument("--"+flag, type=Path, required=True)
    a = p.parse_args()
    package(collect(a.pairs, a.win, a.linux, a.expected), a.out)
