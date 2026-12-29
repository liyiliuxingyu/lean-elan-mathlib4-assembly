#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Produce the standalone GNU/Linux x86-64 module reader archive with an offline self-test."""
import argparse
import gzip
import hashlib
import io
from pathlib import Path
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests/export"))
import module_sample  # noqa: E402

NAME = "LeanModule-Linux-x64"
INDEX = "72b5b72fd6b313adca0ac8ea6dad370d6df17baf422245690a684ea512faf6eb"


def digest(b):
    return hashlib.sha256(b).hexdigest()


def create(binary, output):
    text = (ROOT / "tests/export/Demo-ELF.txt").read_text(encoding="ascii").encode("ascii")
    data, index = module_sample.make(text)
    if digest(index) != INDEX:
        raise ValueError("example index changed")
    program = binary.read_bytes()
    if program[:7] != b"\x7fELF\x02\x01\x01" or program[16:20] != b"\x02\0>\0":
        raise ValueError("expected an x86-64 ELF executable")
    files = {
        "lean-module": program,
        "Example.zip": data,
        "Example.s": module_sample.SOURCE,
        "Example.o": module_sample.sample(),
        "Example.txt": text,
        "Test-Module.sh": (ROOT / "linux/Module-Test.sh").read_text(encoding="ascii").encode("ascii"),
        "README.md": (ROOT / "tests/export/EXTRACT.md").read_text(encoding="utf-8").encode("utf-8"),
        "LICENSE": (ROOT / "LICENSE").read_text(encoding="utf-8").encode("utf-8"),
    }
    files["SHA256SUMS"] = "".join(f"{digest(v)}  {k}\n" for k, v in sorted(files.items())).encode("ascii")
    stream = io.BytesIO()
    with tarfile.open(mode="w", fileobj=stream, format=tarfile.USTAR_FORMAT) as tf:
        for k, v in sorted(files.items()):
            info = tarfile.TarInfo(NAME + "/" + k)
            info.mode = 0o755 if k in ("lean-module", "Test-Module.sh") else 0o644
            info.size = len(v)
            tf.addfile(info, io.BytesIO(v))
    raw = gzip.compress(stream.getvalue(), compresslevel=9, mtime=0)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as f:
        f.write(raw)
    with tarfile.open(output, mode="r:gz") as check:
        if check.getnames() != [NAME + "/" + k for k in sorted(files)]:
            raise ValueError("archive file list changed")
        for k, v in files.items():
            if check.extractfile(NAME + "/" + k).read() != v:
                raise ValueError(k)
    print(digest(output.read_bytes()), output.name, len(files), "files")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("binary", type=Path, help="output of sh linux/build-module.sh")
    p.add_argument("output", type=Path)
    args = p.parse_args()
    create(args.binary, args.output)
