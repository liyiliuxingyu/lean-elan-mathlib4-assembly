#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Archive the pinned Windows rebuild tree. Exclude run outputs by reading only the signed-off list."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import re
import zipfile

PIN = "37f66fe46a20c269fc66ccf4b43173252533bd02184e6e0e9691dc417acc4085"
FIELDS = "8c6b279f95f2ca6508b73b2f7b987d4d184ea92723590a1e019a2d9caeeca65f"
NAME = "LeanAsm-Repack"
LIBRARY = "d90c62a1531e6ec8441c639967d7214de78fe72a90d857485a0716e222c43f27"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def manifest(data, library=False, fields=False):
    require(not (library and fields), "one kit profile required")
    pin, expected = (LIBRARY, 14105) if library else (PIN, 14101)
    if fields:
        pin, expected = FIELDS, 14106
    require(digest(data) == pin, "Windows kit inventory")
    files = {k: h for h, k in (line.split("  ", 1) for line in data.decode("ascii").splitlines())}
    files["SHA256SUMS.txt"] = pin
    require(len(files) == len({k.lower() for k in files}) == expected, "file count")
    return files


def pack(root, output, library=False, fields=False):
    name = "LeanAsm-WinFields" if fields else "LeanAsm-Library" if library else NAME
    files = manifest((root/"SHA256SUMS.txt").read_bytes(), library, fields)
    tag = b".field64 COFF\n" if fields else b".reloc64 COFF\n"
    count = total = objects = imports = tables = 0
    with zipfile.ZipFile(output, "x", allowZip64=True) as z:
        for i, (k, h) in enumerate(sorted(files.items())):
            require(re.fullmatch(r"[a-zA-Z0-9_./+-]+", k) and
                    all(q not in ("", ".", "..") for q in k.split("/")), k)
            data = (root/k).read_bytes()
            require(digest(data) == h, k)
            if k.endswith(".s"):
                require(data.startswith(b".library " if "/Link-Sources/" in k
                                        else tag), k)
                if fields:
                    require(b"\t.hex " not in data and b"\n.reloc64 " not in data, k)
                if (fields or library) and "/Link-Sources/" in k:
                    require(b"\n.image64 " not in data and b"\n.data64 " not in data, k)
                    objects += data.count(b"\n"+tag)
                    imports += data.count(b"\n.import ")
                    tables += data.count(b"\t.reloc ")
                count += 1
            total += len(data)
            entry = zipfile.ZipInfo(name+"/"+k, (2026, 12, 31, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
            if (i+1) % 2000 == 0:
                print("Packed", i+1, flush=True)
    with zipfile.ZipFile(output) as z:
        require(z.namelist() == [name+"/"+k for k in sorted(files)], "unexpected paths")
        for k, h in files.items():
            require(digest(z.read(name+"/"+k)) == h, k)
    require(count == (13157 if fields else 13156 if library else 13155), "expected assembly")
    if library or fields:
        require((objects, imports, tables) == (3630, 10371, 374868), "unexpected members")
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
    ap.add_argument("--library", action="store_true", help="typed library profile")
    ap.add_argument("--fields", action="store_true", help="field records and two-seed application build")
    a = ap.parse_args()
    pack(a.directory, a.output, a.library, a.fields)
