#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the cross-platform proof report and kernel sample kit from reviewed artifacts."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "tests/v5/scan"
sys.path.insert(0, str(SRC))
from test_scan import frame

ROWS = [0, 1, 10, 386682, 585803]
TOTAL = b"modules=12120 declarations=585804 checked=38077 propext=31858 unsupported=515869\n"
REVIEW = "bc5c39b4f059ef66a4ff9236726aac7b88451987a58f6d5f806735265ce3d0b8"


def digest(data):
    return sha256(data).hexdigest()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def assets(win, linux, previous, sample, review, page, checks, executables):
    files = {}

    def add(k, b):
        require(k not in files and re.fullmatch("[a-zA-Z0-9/_+.-]+", k) and ".." not in k, k)
        files[k] = b.read_bytes() if isinstance(b, Path) else b

    add("LICENSE", ROOT/"LICENSE")
    for f in sorted((previous/"LICENSES").rglob("*")):
        if f.is_file():
            add(f.relative_to(previous).as_posix(), f)
    require(any(k.startswith("LICENSES/") for k in files), "licenses")
    add("Index.html", page)
    add("Review.bin", review)
    require(digest(files["Review.bin"]) == REVIEW, "review")
    add("Example/Expected.txt", TOTAL)
    add("Example/Damaged.bin", frame()[:-1])
    for i in ROWS:
        add(f"Example/Row{i}.txt", checks/f"Row{i}.txt")
        require(files[f"Example/Row{i}.txt"].endswith(TOTAL), i)
    for k in ("Direct.tsv", "Strict.tsv", "Examples.bin", "Modules.nul", "Parts.json"):
        add("Example/"+k, sample/k)
    add("Example/Repairs.json", review.parent/"Repairs.json")
    add("Windows/VerifyAssembly.exe", previous/"Windows/VerifyAssembly.exe")
    for tag, base, ext in [("Windows", win, ".exe"), ("Linux", linux, "")]:
        add(tag+"/lean-v5-depth"+ext, executables/("lean-v5-depth"+ext))
        for key in ("Review.o", "Review.field64", "lean-proof-scan"+ext):
            add(tag+"/"+key, base/key)
        require((base/"Again.o").read_bytes() == files[tag+"/Review.o"], tag)
        add(tag+"/lean-fieldview"+ext, previous/tag/("lean-fieldview"+ext))
    for k in ("lean4/lean-proof-scan.s", "lean4/proof-scan.inc", "windows/audit.py", "windows/win7-apis.tsv"):
        add("Source/"+k, ROOT/k)
    for k in ("build.py", "test_scan.py", "history.json", "verify_history.py", "render.py",
              "Review.js", "Review.css", "Index.html.in"):
        add("Source/tests/v5/scan/"+k, SRC/k)
    add("Linux.sh", SRC/"Linux.sh")
    for name in ("README.txt", "Pick.cmd"):
        encoding = "utf-8-sig" if name.endswith(".txt") else "ascii"
        add(name, (SRC/name).read_text("utf8").replace("\n", "\r\n").encode(encoding))
    needed = [k for k in sorted(files) if k.startswith(("Example/", "Windows/"))]
    needed += ["Review.bin", "Linux/Review.o", "Linux/Review.field64"]
    commands = "\n".join('call :check "' + k.replace("/", "\\") + '" ' +
                         digest(files[k]) + " || goto done" for k in needed)
    test = (SRC/"Win7-Test.cmd").read_text("ascii")
    require(test.count("@CHECK@") == 1, "hash template")
    add("Win7-Test.cmd", test.replace("@CHECK@", commands).replace("\n", "\r\n").encode("ascii"))
    return files


def package(win, linux, previous, sample, review, page, checks, executables, output):
    items = assets(win, linux, previous, sample, review, page, checks, executables)
    hashes = {k: digest(v) for k, v in items.items()}
    require(hashes == json.loads((SRC/"pins.json").read_bytes()), "unexpected release files")
    items["SHA256SUMS.txt"] = "".join(hashes[k]+"  "+k+"\n" for k in sorted(hashes)).encode()
    require(len(items) == len({k.casefold() for k in items}), "path collision")
    with zipfile.ZipFile(output, "x") as z:
        for k in sorted(items):
            mode = 0o755 if k == "Linux.sh" or k.startswith("Linux/lean-") else 0o644
            meta = zipfile.ZipInfo("LeanAsm-Proof-Scan/"+k, (2027,1,2,0,0,0))
            meta.create_system = 3
            meta.external_attr = (0o100000 | mode) << 16
            z.writestr(meta, items[k], zipfile.ZIP_DEFLATED, compresslevel=6)
    print("PASS", len(items), output.stat().st_size, digest(output.read_bytes()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in "win linux previous sample review page checks executables output".split():
        parser.add_argument(key, type=Path)
    package(**vars(parser.parse_args()))
