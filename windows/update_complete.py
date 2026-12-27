#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Combine the archived Studio SDK with the two native assembly rebuild kits."""
import argparse
import io
import json
import os
from pathlib import Path
import tempfile
import zipfile

import builder
import combined as c
from rebuild_sdk import digest, require, stable

# This upgrade accepts the reviewed offline SDK, including its original Studio
# and proof replay, instead of requiring a matching local copy of LLVM.
BASE = "a39f24bda4e55b1f1ea128bf1e1b55c964683faf4c823dfcdcfea031592b7c08"
TOOLS = ("lean-assemble.exe", "lean-object.exe", "lean-v5-check.exe")
SAVED = (c.OFFLINE, c.BUILDER, c.KERNEL)


def validate_member(source, base, name):
    data = source.read(c.FOLDER + name)
    require(digest(data) == base[name], "modified " + name)
    return json.loads(data)


def inputs(source, base, portable):
    def load(name):
        return validate_member(source, base, name)
    kit = load(c.OFFLINE + "OFFLINE.json")["files"]
    config = load(c.BUILDER + builder.MANIFEST)
    builder.validate(config)
    tools = config["files"]
    replay = load(c.KERNEL + "LINK.json")
    shell = load(c.OFFLINE + "reports/shell.json")
    native = load(c.OFFLINE + "reports/NATIVE.json")
    for prefix, table, index in ((c.BUILDER, tools, builder.MANIFEST),
                                 (c.OFFLINE, kit, "OFFLINE.json")):
        files = {k[len(prefix):]: h for k, h in base.items()
                 if k.startswith(prefix) and k != prefix + index}
        require(files == table, "mixed base files in " + prefix)
    require(all(base.get(c.KERNEL + k) == h for k, h in replay["files"].items()) and
            config["compiler"] == kit["bin/lean.exe"] and
            config["via_object"] == config["studio"] == config["recovery"] == 1,
            "incomplete Studio or replay inputs")
    require(kit["reports/SOLVER.json"] == tools["lib/SOLVER.json"] ==
            replay["solver_build_sha256"] == shell["solver_build_sha256"] and
            tools["lib/libcadical.a"] == shell["runtime"]["libcadical.a"] ==
            replay["runtime"]["libcadical.a"], "mixed solver builds")
    require(shell["files"]["utf8.o"] == replay["files"]["utf8.o"] == tools["lib/utf8.o"] and
            replay["archive_sha256"] == native["archive_sha256"] and
            replay["cpp_build_sha256"] == kit["reports/RUNTIME.json"], "mixed runtime builds")
    updated = {}
    with zipfile.ZipFile(portable) as z:
        for name in TOOLS:
            data = z.read(c.PORTABLE + "bin/" + name)
            tools[name] = digest(data)
            updated[c.BUILDER + name] = data
    builder.validate(config)
    updated[c.BUILDER + builder.MANIFEST] = stable(config)
    return kit, tools, updated


def compose(source, target, portable, lean_kit, elan_kit, proxies, reserve_mib=0):
    """Upgrade a trusted base ZIP. Check locally produced inputs against one another."""
    base = c.manifest(source)
    kit, tools, updated = inputs(source, base, portable)
    build = c.Archive(target, reserve_mib)
    for name, path in (("README.txt", "Complete-Guide.txt"), ("Test-All.cmd", "Test-All.cmd")):
        build.add(name, io.BytesIO(c.text_file(path)))
    for item in source.infolist():
        key = item.filename[len(c.FOLDER):]
        if key.startswith(SAVED):
            if key in updated:
                build.add(key, io.BytesIO(updated[key]))
            else:
                with source.open(item) as f:
                    build.add(key, f, base[key])
    build.loaded(portable, c.PORTABLE, c.PORTABLE)
    c.rebuild_kit(build, elan_kit)
    build.loaded(proxies, c.ELAN, c.ELAN, "ELAN.json")
    c.lean_rebuild_kit(build, lean_kit, kit, tools)
    require(c.NATIVE_ELAN <= build.sums.keys() and
            c.LEAN_REBUILD + "Plan/lean.layout" in build.sums and
            any(k.startswith(c.LEAN_REBUILD + "Link-Sources/") for k in build.sums),
            "need the native rebuild kits with assembly inputs")
    require(all(build.sums[c.BUILDER + k] == build.sums[c.PORTABLE + "bin/" + k]
                for k in TOOLS), "inconsistent Builder and portable tools")
    c.native_inventories(build.sums)
    build.finish()
    return build.sums


def update(args):
    archive = args.archive.resolve()
    require(archive.suffix.lower() == ".zip" and not archive.exists(), "use a new ZIP file")
    for path in (args.base, args.portable, args.lean_rebuild, args.elan_rebuild, args.elan):
        require(path.is_file(), "need a ZIP file for " + str(path))
    c.headroom(args.reserve_mib)
    archive.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=archive.parent) as scratch:
        result = Path(scratch) / archive.name
        with args.base.open("rb") as stream:
            require(c.transfer(stream, reserve_mib=args.reserve_mib) == BASE,
                    "use the original stage 85 complete ZIP")
            stream.seek(0)
            with zipfile.ZipFile(stream) as z, zipfile.ZipFile(result, "x", allowZip64=True) as out:
                expected = compose(z, out, args.portable, args.lean_rebuild, args.elan_rebuild,
                                   args.elan, args.reserve_mib)
        signature = c.check(result, expected, reserve_mib=args.reserve_mib)
        if os.name == "nt":
            result.rename(archive)
        else:
            os.link(result, archive)
    return signature


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key, help_text in (("base", "stage 85 complete ZIP"),
                           ("portable", "LeanAsm-Windows-x64 ZIP with the updated assembly tools"),
                           ("lean-rebuild", "Lean-Rebuild ZIP including Link-Sources"),
                           ("elan-rebuild", "Elan-Rebuild ZIP with elan.layout"),
                           ("elan", "native Elan proxy ZIP from elan_proxies.py"),
                           ("archive", "new output ZIP")):
        parser.add_argument("--" + key, type=Path, required=True, help=help_text)
    parser.add_argument("--reserve-mib", type=int, default=0,
                        help="optional Windows physical and commit memory reserve")
    update(parser.parse_args())
