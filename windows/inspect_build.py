#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the standalone COFF inspector with GNU binutils for Windows x64."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from audit import audit
from build import ROOT, WIN, coff
from object_fixture import SOURCE, sample

NAME = "LeanInspect-Windows-x64"


def digest(data):
    return sha256(data).hexdigest()


def windows_text(name):
    content = (WIN / name).read_bytes()
    return content.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")


def compile_tools(obj, out, prefix=""):
    def assemble(name, data, symbol):
        subprocess.run([prefix + "as", "--64", "-I", ROOT / "mathlib4", "-I", WIN,
                        "-I", ROOT, "--defsym", symbol + "=1", "-o", name + ".o", "-"],
                       input=data, cwd=obj, check=True)

    def link(name, *objects):
        filename = name + ".exe"
        subprocess.run([prefix + "ld", "-m", "i386pep", "--subsystem", "console:6.1",
                        "--major-os-version", "6", "--minor-os-version", "1",
                        "--no-insert-timestamp", "--dynamicbase", "--nxcompat", "--stack",
                        "33554432,4194304", "--disable-high-entropy-va", "-s", "-e",
                        "win_start", "-o", filename, *objects, "-lkernel32", "-lshell32"],
                       cwd=obj, check=True)
        with (out / filename).open("xb") as f:
            f.write((obj / filename).read_bytes())

    # Use the portable pair verbatim, including support for fixed object images.
    sha = "\n".join(coff(ROOT / "mathlib4/sha256.s")) + "\n"
    assemble("sha256", sha.encode("utf-8"), "WIN64")
    for name in ("lean-object", "lean-assemble"):
        assemble(name, (WIN / (name + ".s")).read_bytes(), "WIN64")
        link(name, name + ".o", "sha256.o")
    assemble("LeanInspect", (WIN / "builder.s").read_bytes(), "INSPECT_ONLY")
    link("LeanInspect", "LeanInspect.o")


def package(path, prefix=""):
    path.mkdir(parents=True, exist_ok=False)
    obj, out = path / "obj", path / NAME
    obj.mkdir()
    out.mkdir()
    compile_tools(obj, out, prefix)
    files = {
        "Example.obj": sample(),
        "Example.s": SOURCE,
        "LICENSE": (ROOT / "LICENSE").read_bytes(),
        "Inspect-Object.cmd": windows_text("Inspect-Object.cmd"),
        "Win7-Test.cmd": windows_text("Inspect-Test.cmd"),
        "README.txt": b"\xef\xbb\xbf" + windows_text("INSPECT.md"),
        "Win7-PE.txt": audit(out).replace("\n", "\r\n").encode("utf-8"),
    }
    for name, data in files.items():
        with (out / name).open("xb") as f:
            f.write(data)
    hashes = {p.name: digest(p.read_bytes()) for p in sorted(out.iterdir(), key=lambda p: p.name)}
    with (out / "SHA256SUMS.txt").open("xb") as f:
        f.write("".join(f"{h}  {n}\n" for n, h in hashes.items()).encode("ascii"))
    archive = path / (NAME + ".zip")
    with ZipFile(archive, "x") as z:
        for file in sorted(out.iterdir(), key=lambda p: p.name):
            entry = ZipInfo(NAME + "/" + file.name)
            entry.create_system = 0
            entry.external_attr = 32
            z.writestr(entry, file.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(archive) as z:
        if z.testzip() or len(z.infolist()) != len(hashes) + 1:
            raise ValueError("archive verification failed")
        for name, hexdigest in hashes.items():
            if digest(z.read(NAME + "/" + name)) != hexdigest:
                raise ValueError("archive bytes changed for " + name)
    print(digest(archive.read_bytes()), archive)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="fresh output directory")
    parser.add_argument("--prefix", default="", help="e.g. x86_64-w64-mingw32-")
    args = parser.parse_args()
    package(args.out.resolve(), args.prefix)
