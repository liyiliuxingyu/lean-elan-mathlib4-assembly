#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the pinned image sources, reconstructed objects, link inputs and offline run."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "windows"))
from elan_images import checked_sources, file_in, read_inputs
from rebuild_sdk import digest, hash_path, require, stable


def verify(source, rebuilt, tests):
    known = json.loads((HERE / "ELAN-IMAGES.json").read_bytes())
    previous = json.loads((HERE / "ELAN-ASSEMBLY.json").read_bytes())
    require(known["version"] == previous["version"] and known["target"] == previous["target"]
            and known["tests"] == previous["regenerated_tests"]
            and known["offline_checks"] == previous["tests"]
            and known["objects"] == previous["objects"]
            and known["totals"]["object_bytes"] == previous["sizes"]["object"]
            and known["executable"] == previous["programs"]["regenerated"]["sha256"]
            and known["executable"] != previous["programs"]["reference"]["sha256"], "reference mismatch")
    if source is None:
        print("Elan image reference matches the regenerated release")
        return
    source = source.resolve(strict=True)
    require(hash_path(file_in(source, "IMAGES.json")) == known["images"]
            and hash_path(file_in(source, "UNITS.tsv")) == known["index"], "different source set")
    require(not any(p.suffix.lower() in {".rlib", ".a", ".o", ".obj", ".exe", ".dll"}
                    for p in source.rglob("*")), "unexpected binary input")
    meta, _, rows = checked_sources(source)
    recipe = (source / "ELAN-SOURCES.json").read_bytes()
    index = (source / "REFERENCE.tsv").read_bytes()
    for a, b in ((recipe[:-1], index), (recipe, index + b"\n")):
        try:
            read_inputs(a, b)
        except ValueError:
            continue
        raise AssertionError("unexpected acceptance of modified input")
    rebuilt = rebuilt.resolve(strict=True)
    for row in rows:
        path = file_in(rebuilt, "objects/" + row["name"] + "/module.o")
        require(hash_path(path) == row["object"], "changed object: " + row["name"])
    for name, expected in meta["files"].items():
        if name.startswith("LICENSES/"):
            require(hash_path(file_in(rebuilt, name)) == expected, "modified license")
    linked = rebuilt / "regenerated"
    files = {p.relative_to(linked).as_posix(): hash_path(p) for p in linked.rglob("*")
             if p.is_file() and p.suffix in (".rlib", ".a", ".o", ".rsp")}
    require(len(files) == known["link_inputs"] and digest(stable(files)) == known["link_inputs_sha256"],
            "changed libraries, objects or link command")
    require(hash_path(file_in(linked, "elan.exe")) == known["executable"], "changed program")
    require(hash_path(tests) == known["tests"], "different offline results")
    print(len(rows), "objects,", len(files), "link inputs, executable and offline tests verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "rebuilt", "tests"):
        parser.add_argument(key, nargs="?", type=Path)
    args = parser.parse_args()
    if bool(args.source) != bool(args.rebuilt) or bool(args.source) != bool(args.tests):
        parser.error("use no arguments or supply the source directory, build directory and TESTS.json")
    verify(args.source, args.rebuilt, args.tests)
