#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a separate modern Windows Studio directory from the verified stage 91 ZIP."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from audit import inspect
import builder
import combined
from inspect_build import compile_tools, windows_text

BASE = "ffd41dc665308a65d7aa6d90972ed26b1684989596e7721f41ff94966bb6087e"
FOLDER = "Lean-Builder-92"


def digest(data):
    return sha256(data).hexdigest()


def require(ok, what):
    if not ok:
        raise ValueError(what)


def compile_updates(scratch):
    scratch.mkdir(parents=True, exist_ok=False)
    obj, out = scratch / "obj", scratch / "tools"
    obj.mkdir()
    out.mkdir()
    compile_tools(obj, out)
    builder.build_driver(out, utf8=True)
    tools = {}
    for name, command in (("LeanAsmBuild.exe", b"--inspect"), ("lean-object.exe", b"--listing"),
                          ("lean-assemble.exe", b"--check")):
        path = out / name
        data = path.read_bytes()
        if name != "LeanAsmBuild.exe":
            require(inspect(data)[0] == "console", name)
        require(command in subprocess.check_output([path, "--help"], timeout=120), name)
        tools[name] = data
    tools["README.txt"] = windows_text("Builder-Guide.txt")
    return tools


def build(base, scratch, archive):
    require(os.name == "nt", "build on Windows x64")
    require(not os.path.lexists(archive), "select a new ZIP")
    require(archive.parent.is_dir() and archive.parent.resolve() == archive.parent, "ZIP parent")
    with base.open("rb") as stream:
        require(sha256_file(stream) == BASE, "need the unmodified stage 91 complete archive")
        stream.seek(0)
        with ZipFile(stream) as source:
            entries = combined.manifest(source)
            prefix = combined.FOLDER + combined.BUILDER
            metadata = builder.MANIFEST
            data = source.read(prefix + metadata)
            require(digest(data) == entries[combined.BUILDER + metadata], "builder manifest")
            info = json.loads(data)
            builder.validate(info)
            files = info["files"]
            require({combined.BUILDER + k: v for k, v in files.items()} ==
                    {k: v for k, v in entries.items()
                     if k.startswith(combined.BUILDER) and k != combined.BUILDER + metadata},
                    "inconsistent stage 91 file list")
            require(info["compiler"] == entries[combined.OFFLINE + "bin/lean.exe"] and
                    files["lib/SOLVER.json"] == entries[combined.OFFLINE + "reports/SOLVER.json"] and
                    "lib/utf8.o" in files, "mismatched SDK")
            changes = compile_updates(scratch)
            require(changes.keys() <= files.keys(), "unexpected update")
            info["native_listing"] = 1
            with ZipFile(archive, "x", allowZip64=True) as z:
                def emit(name, content):
                    combined.validate_name(name)
                    item = ZipInfo(FOLDER + "/" + name)
                    item.create_system = 0
                    item.external_attr = 32
                    z.writestr(item, content, compress_type=ZIP_DEFLATED, compresslevel=3)

                for name in sorted(files):
                    data = source.read(prefix + name)
                    require(digest(data) == files[name], "changed input " + name)
                    if name in changes:
                        data = changes[name]
                        files[name] = digest(data)
                    if len(data) > 1 << 24:
                        print("Packing", name, len(data), flush=True)
                    emit(name, data)
                    del data
                builder.validate(info)
                emit(metadata, builder.canonical(info))

    with ZipFile(archive) as z:
        require(len(z.infolist()) == len(files) + 1, "member count")
        require(json.loads(z.read(FOLDER + "/" + metadata)) == info, "written manifest")
        for name, expected in files.items():
            with z.open(FOLDER + "/" + name) as entry:
                require(sha256_file(entry) == expected, "written file " + name)
    with archive.open("rb") as f:
        print("Verified", len(files) + 1, "entries", sha256_file(f), archive, flush=True)


def sha256_file(stream):
    h = sha256()
    while chunk := stream.read(4 << 20):
        h.update(chunk)
    return h.hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True, help="new build directory")
    parser.add_argument("--archive", type=Path, required=True, help="new output file")
    args = parser.parse_args()
    build(args.base.resolve(strict=True), args.scratch.absolute(), args.archive.absolute())
