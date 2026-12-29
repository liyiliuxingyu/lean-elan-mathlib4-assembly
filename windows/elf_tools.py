#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Package a standalone Win64 reader and assembler for LeanAsm x86-64 ELF modules."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import sys
import tempfile
import zipfile

import audit
import build

ROOT = build.ROOT
sys.path.insert(0, str(ROOT / "linux"))
from elf_fixture import sample, SOURCE  # noqa: E402

NAME = "LeanELF-Windows-x64"
GOLDEN = "0e377acb8479da964e8257c5e1c14a93ec6e478df5e88c4b64a8b06ca1ac1a50"


def digest(data):
    return sha256(data).hexdigest()


def save(path, data):
    with path.open("xb") as f:
        f.write(data)
    if path.read_bytes() != data:
        raise OSError(f"write failed: {path}")


def command(folder, prefix):
    exe = folder / "lean-elf.exe"
    source = ("\n".join(build.coff(ROOT / "windows/lean-elf.s")) + "\n").encode("utf-8")
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        obj = Path(tmp) / "lean-elf.o"
        build.run(prefix + "as", "--64", "-I", ROOT/"mathlib4", "-I", ROOT/"windows", "-I", ROOT,
                  "--defsym", "WIN64=1", "-o", obj, "-", input=source, cwd=ROOT)
        build.run(prefix + "ld", "-m", "i386pep", "--subsystem", "console:6.1",
                  "--major-os-version", "6", "--minor-os-version", "1", "--stack", "33554432,4194304",
                  "--no-insert-timestamp", "--dynamicbase", "--nxcompat", "--disable-high-entropy-va",
                  "-s", "-e", "win_start", "-o", exe, obj, "-lkernel32", "-lshell32", cwd=ROOT)
    kind, imports = audit.inspect(exe.read_bytes())
    if kind != "console" or set(imports) != {"kernel32.dll", "shell32.dll"}:
        raise ValueError(("unexpected Windows dependencies", kind, imports))
    print(digest(exe.read_bytes()), exe.name, flush=True)


def create(parent, archive, prefix):
    folder = parent / NAME
    if archive.exists() or folder.exists():
        raise FileExistsError("use a fresh output folder and archive")
    folder.mkdir(parents=True)
    command(folder, prefix)
    text = (ROOT / "tests/export/Demo-ELF.txt").read_text(encoding="ascii").encode("ascii")
    if digest(text) != GOLDEN:
        raise ValueError("expected the reviewed example listing")
    save(folder / "Example.o", sample())
    save(folder / "Example.s", SOURCE)
    save(folder / "Example.txt", text)
    save(folder / "LICENSE", (ROOT / "LICENSE").read_text(encoding="utf-8").encode("utf-8"))
    for src, dst, encoding in [("Inspect-ELF.cmd", "Inspect-ELF.cmd", "ascii"),
                               ("ELF-Test.cmd", "Win7-Test.cmd", "ascii"),
                               ("ELF-Readme.txt", "README.txt", "utf-8-sig")]:
        s = (ROOT / "windows" / src).read_text(encoding="utf-8")
        save(folder / dst, s.replace("\n", "\r\n").encode(encoding))
    archive_folder(folder, archive)


def archive_folder(folder, archive):
    report = audit.audit(folder)
    save(folder / "Win7-PE.txt", report.replace("\n", "\r\n").encode("ascii"))
    files = {p.name: p.read_bytes() for p in sorted(folder.iterdir(), key=lambda p: p.name.casefold())}
    files["SHA256SUMS.txt"] = "".join(f"{digest(data)}  {k}\r\n" for k, data in files.items()).encode("ascii")
    save(folder / "SHA256SUMS.txt", files["SHA256SUMS.txt"])
    archive.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive, "x") as z:
        for k, data in sorted(files.items()):
            info = zipfile.ZipInfo(folder.name + "/" + k, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 0
            info.external_attr = 0x20
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(archive) as z:
        if z.namelist() != [folder.name + "/" + k for k in sorted(files)]:
            raise ValueError("file list mismatch")
        for k, data in files.items():
            if z.read(folder.name + "/" + k) != data or (folder / k).read_bytes() != data:
                raise ValueError(k)
    print(next(x for x in report.splitlines() if x.startswith("PASS: ")))
    print(digest(archive.read_bytes()), archive.name, len(files), "files")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True, help="parent of the new " + NAME + " folder")
    ap.add_argument("--zip", type=Path, required=True)
    ap.add_argument("--prefix", default="" if os.name == "nt" else "x86_64-w64-mingw32-")
    opts = ap.parse_args()
    create(opts.out.resolve(), opts.zip.resolve(), opts.prefix)
