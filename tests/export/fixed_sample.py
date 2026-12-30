#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""A real, deliberately non-closed module sample with all five driver objects."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
from struct import pack
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from check_exports import audit_exports, coff_exports, elf_exports, read_header
from pack_fixture import canonical, digest, header
from assembly_export import require

KEEP = {"Init", "Init.Data.Bool", "Std", "Lean", "Lake", "Batteries.Classes.Cast",
        "Mathlib.Data.Bool.Basic", "Mathlib.Data.Nat.Prime.Basic", "Mathlib.Data.Nat.Prime.Infinite"}


def library(items, platform):
    names = bytearray()
    offsets = []
    members = bytearray()
    scan = coff_exports if platform == "windows" else elf_exports
    for name, obj in items:
        for sym in scan(obj):
            names.extend(sym + b"\0")
            offsets.append(len(members))
        members.extend(header(name + "/", len(obj)) + obj + b"\n" * (len(obj) % 2))
    names.extend(b"\0" * (len(names) % 2))
    size = len(names) + (len(offsets) + 1) * 4
    index = pack(f">{len(offsets)+1}I", len(offsets), *(68+size+n for n in offsets))
    result = b"!<arch>\n" + header("/", size) + index + names + members
    audit_exports(io.BytesIO(result), platform)
    return result


def extract(src, out):
    meta = json.loads((src / "NATIVE.json").read_bytes())
    platform = meta["platform"]
    text = (src / "MODULES.tsv").read_bytes()
    ref = json.loads((Path(__file__).parent / f"PACKED-{platform.upper()}.json").read_bytes())
    require(digest(text) == meta["modules_sha256"] == ref["files"]["MODULES.tsv"], "wrong table")
    require(digest((src / "NATIVE.json").read_bytes()) == ref["files"]["NATIVE.json"], "wrong profile")
    rows = text.decode("ascii").splitlines()
    selected = [rows[0]]
    items = []
    files = {}
    with (src / "libLeanAsm.a").open("rb") as stream:
        require(sha256_stream(stream) == meta["archive_sha256"], "wrong archive")
        stream.seek(8)
        key, size = read_header(stream.read(60))
        require(key == b"/" and size % 2 == 0, "wrong index")
        stream.seek(size, 1)
        for line in rows[1:]:
            row = line.split("\t")
            member = row[3]
            if member in meta["programs"]:
                obj = (src / member).read_bytes()
                files[member] = obj
            else:
                key, size = read_header(stream.read(60))
                require(key == (member + "/").encode("ascii"), member)
                if row[0] not in KEEP:
                    stream.seek(size + size % 2, 1)
                    continue
                obj = stream.read(size)
                stream.seek(size % 2, 1)
                row[3] = f"m{len(items):06}.o"
                items.append((row[3], obj))
            require(digest(obj) == row[5], member)
            selected.append("\t".join(row))
        require(not stream.read(1), "extra archive member")
    require(len(items) == len(KEEP) and len(files) == 5, "missing sample input")
    for key, h in ref["files"].items():
        if key.startswith("LICENSES/"):
            files[key] = (src / key).read_bytes()
            require(digest(files[key]) == h, key)
    lib = library(items, platform)
    table = ("\n".join(selected) + "\n").encode()
    record = {k: meta[k] for k in ("programs", "target", "platform", "schema")}
    record.update(archive_sha256=digest(lib), modules_sha256=digest(table), members=len(items))
    files.update({"MODULES.tsv": table, "NATIVE.json": canonical(record), "libLeanAsm.a": lib})
    require(len(files) == 22, "missing notices")
    out.mkdir(parents=True)
    for k, content in files.items():
        file = out / k
        file.parent.mkdir(parents=True, exist_ok=True)
        with file.open("xb") as stream:
            stream.write(content)
    print(platform, len(items), "members, 5 drivers", digest(lib))


def sha256_stream(stream):
    h = sha256()
    while data := stream.read(4 << 20):
        h.update(data)
    return h.hexdigest()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("native", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    extract(a.native.resolve(strict=True), a.out.resolve())
