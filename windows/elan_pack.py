#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Derive a fixed, source-only packing order for Windows Elan 4.2.4.

The two files here describe membership, expected SHA-256 values and the
MinGW driver options. They contain no object, symbol index or archive data.
The native packer can use these files without Python, LLVM or a Rust SDK.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil

from elan_emit import prng_recipe
from elan_images import checked_sources, file_in
from elan_native import response
from elan_sources import AFTER, BEFORE, DLL
from rebuild_sdk import digest, hash_path, require, stable

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "tools/elan-inputs.json"
REFERENCE = ROOT / "tests/export/ELAN-IMAGES.json"


def expected():
    ref = json.loads(REFERENCE.read_bytes())
    files = json.loads(INPUTS.read_bytes())
    require(len(files) == ref["link_inputs"] == 167 and
            digest(stable(files)) == ref["link_inputs_sha256"], "linker input table changed")
    return files


def plan(source):
    meta, _, rows = checked_sources(source)
    ref = json.loads(REFERENCE.read_bytes())
    require(hash_path(source / "IMAGES.json") == ref["images"] and
            hash_path(source / "UNITS.tsv") == ref["index"], "image report changed")
    sources = {item["name"]: item for item in rows}
    hashes = expected()
    lines = []
    used = Counter()
    libraries = []

    def header(kind, name):
        lines.append(f"{kind}\t{name}\t{hashes.pop(name)}\n")

    def unit(kind, label, key):
        u = sources[key]
        if kind == "O":
            require(hashes.pop(label) == u["object"], "changed startup object")
        used[key] += 1
        name = u["source"][:-2] + ".o"
        lines.append(f"{kind}\t{label}\t{u['sha256']}\t{name}\t{u['object']}\n")

    def imports(label, names):
        header("I", label)
        for name in names:
            unit("M", name, "imports/" + name[:-2])

    for name in meta["order"]:
        header("G", name)
        for i, key in enumerate(meta["crates"][name]["members"]):
            unit("M", f"m{i:03}.o", "src/" + key)
        libraries.append(name)
    for key, label in [("support/symbols", "symbols.o"), ("src/elan_init", "elan_init.o"),
                       ("src/rust_allocator", "rust_allocator.o"), ("support/aliases", "aliases.o")]:
        unit("O", label, key)
    libraries.append("aliases.o")
    for name in meta["std"]["order"]:
        members = [u["source"][:-2] for u in meta["std"]["units"] if u["lib"] == name]
        if members:
            header("C", name)
            for key in members:
                unit("M", "module.o", key)
            libraries.append(name)
            if name.startswith("libstd-"):
                imports("libprng.a", [n for n, _ in prng_recipe()[0]])
                libraries.append("libprng.a")
    imports(DLL, meta["imports"]["members"])
    args = response(BEFORE + libraries + AFTER)
    require(digest(args) == hashes.get("link.rsp"), "linker options changed")
    header("R", "link.rsp")
    # Two C units belong to two different crates and are assembled twice.
    require(not hashes and set(used) == set(sources) and Counter(used.values()) == {1: 607, 2: 2}
            and all(k.startswith("src/c-") for k, n in used.items() if n > 1), "incomplete plan")
    return {"ELAN.tsv": "".join(lines).encode("ascii"), "link.rsp": args}


def copy_core(source, dest):
    require(not dest.exists() and not dest.is_relative_to(source), "use a new sibling directory")
    dest.mkdir(parents=True)
    # Only copy catalogued inputs. Ignore unrelated local files.
    meta = json.loads((source / "ELAN-SOURCES.json").read_bytes())
    names = ["IMAGES.json", "UNITS.tsv", "ELAN-SOURCES.json", "REFERENCE.tsv"]
    names.extend(f"Images/e{i:03}.s" for i in range(609))
    names.extend(k for k in meta["files"] if k.startswith("LICENSES/"))
    for name in names:
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file_in(source, name), target)


def prepare(source, dest):
    data = plan(source)
    copy_core(source, dest)
    for name, raw in data.items():
        (dest / name).write_bytes(raw)
        print(name, len(raw), digest(raw))
    check_plan(dest)


def check_plan(source):
    for name, raw in plan(source).items():
        require((source / name).read_bytes() == raw, "invalid plan " + name)
    print("609 sources, 611 uses and 167 output digests checked")


def check_output(dest):
    files = expected()
    for name, h in files.items():
        path = (dest / name).resolve(strict=True)
        require(path.is_relative_to(dest) and hash_path(path) == h, "different output " + name)
    print("160 Rust libraries, two import libraries, four objects and link.rsp verified")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(required=True, dest="command")
    for command in ("prepare", "check-plan", "check-output"):
        sub = cmds.add_parser(command)
        sub.add_argument("folder", type=Path)
        if command == "prepare":
            sub.add_argument("out", type=Path)
    args = parser.parse_args()
    folder = args.folder.resolve(strict=True)
    if args.command == "prepare":
        prepare(folder, args.out.resolve())
    elif args.command == "check-plan":
        check_plan(folder)
    else:
        check_output(folder)


if __name__ == "__main__":
    main()
