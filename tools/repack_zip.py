#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Archive the pinned Windows rebuild tree. Exclude run outputs by reading only the signed-off list."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import re
import zipfile

PIN = "37f66fe46a20c269fc66ccf4b43173252533bd02184e6e0e9691dc417acc4085"
NAME = "LeanAsm-Repack"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def manifest(data):
    require(digest(data) == PIN, "Windows kit inventory")
    files = {k: h for h, k in (line.split("  ", 1) for line in data.decode("ascii").splitlines())}
    files["SHA256SUMS.txt"] = PIN
    require(len(files) == len({k.lower() for k in files}) == 14101, "file count")
    return files


def pack(root, output):
    files = manifest((root/"SHA256SUMS.txt").read_bytes())
    count = total = 0
    with zipfile.ZipFile(output, "x", allowZip64=True) as z:
        for i, (k, h) in enumerate(sorted(files.items())):
            require(re.fullmatch(r"[a-zA-Z0-9_./+-]+", k) and
                    all(q not in ("", ".", "..") for q in k.split("/")), k)
            data = (root/k).read_bytes()
            require(digest(data) == h, k)
            if k.endswith(".s"):
                require(data.startswith(b".library " if "/Link-Sources/" in k
                                        else b".reloc64 COFF\n"), k)
                count += 1
            total += len(data)
            entry = zipfile.ZipInfo(NAME+"/"+k, (2026, 12, 31, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
            if (i+1) % 2000 == 0:
                print("Packed", i+1, flush=True)
    with zipfile.ZipFile(output) as z:
        require(z.namelist() == [NAME+"/"+k for k in sorted(files)], "unexpected paths")
        for k, h in files.items():
            require(digest(z.read(NAME+"/"+k)) == h, k)
    require(count == 13155, "expected assembly")
    with output.open("rb") as stream:
        h = sha256()
        for block in iter(lambda: stream.read(4 << 20), b""):
            h.update(block)
    print(output.name, len(files), "files", count, "assembly", total, "bytes uncompressed",
          output.stat().st_size, "bytes", h.hexdigest())


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("directory", type=Path)
    ap.add_argument("output", type=Path)
    a = ap.parse_args()
    pack(a.directory, a.output)
