#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the standalone Win64 module picker and a verified local example."""
import argparse
import os
from pathlib import Path
import sys
import tempfile

import audit
import build
from elf_tools import archive_folder, digest, save, GOLDEN, ROOT

sys.path.insert(0, str(ROOT / "tests/export"))
import module_sample  # noqa: E402

NAME = "LeanModule-Windows-x64"
INDEX = "72b5b72fd6b313adca0ac8ea6dad370d6df17baf422245690a684ea512faf6eb"


def command(folder, prefix):
    exe = folder / "lean-module.exe"
    objects = []
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        for path in ("windows/lean-module.s", "elan/inflate.s", "mathlib4/sha256.s"):
            source = ("\n".join(build.coff(ROOT/path)) + "\n").encode("utf-8")
            obj = Path(tmp)/(Path(path).stem + ".obj")
            build.run(prefix + "as", "--64", "--defsym", "WIN64=1", "-o", obj, "-",
                      input=source, cwd=ROOT)
            objects.append(obj)
        build.run(prefix + "ld", "-m", "i386pep", "--subsystem", "console:6.1",
                  "--major-os-version", "6", "--minor-os-version", "1", "--stack", "33554432,4194304",
                  "--no-insert-timestamp", "--dynamicbase", "--nxcompat", "--disable-high-entropy-va",
                  "-s", "-e", "win_start", "-o", exe, *objects, "-lkernel32", "-lshell32", cwd=ROOT)
    kind, imports = audit.inspect(exe.read_bytes())
    if kind != "console" or set(imports) != {"kernel32.dll", "shell32.dll"}:
        raise ValueError(("unexpected Windows dependencies", kind, imports))
    print(digest(exe.read_bytes()), exe.name, flush=True)


def create(parent, archive, prefix):
    folder = parent / NAME
    if archive.exists() or folder.exists():
        raise FileExistsError("use a fresh output folder and archive")
    text = (ROOT / "tests/export/Demo-ELF.txt").read_text(encoding="ascii").encode("ascii")
    data, index = module_sample.make(text)
    if digest(index) != INDEX or digest(text) != GOLDEN:
        raise ValueError("example changed")
    folder.mkdir(parents=True)
    command(folder, prefix)
    save(folder / "Example.zip", data)
    save(folder / "Example.s", module_sample.SOURCE)
    save(folder / "Example.o", module_sample.sample())
    save(folder / "Example.txt", text)
    save(folder / "LICENSE", (ROOT / "LICENSE").read_text(encoding="utf-8").encode("utf-8"))
    for src, dst, encoding in [("Extract-Demo.cmd", "Extract-Demo.cmd", "ascii"),
                               ("Module-Test.cmd", "Win7-Test.cmd", "ascii"),
                               ("Module-Readme.txt", "README.txt", "utf-8-sig")]:
        s = (ROOT / "windows" / src).read_text(encoding="utf-8")
        save(folder / dst, s.replace("\n", "\r\n").encode(encoding))
    archive_folder(folder, archive)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True, help="parent of " + NAME)
    ap.add_argument("--zip", type=Path, required=True)
    ap.add_argument("--prefix", default="" if os.name == "nt" else "x86_64-w64-mingw32-")
    a = ap.parse_args()
    create(a.out.resolve(), a.zip.resolve(), a.prefix)
