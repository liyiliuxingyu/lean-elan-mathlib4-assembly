#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit a trusted Lean assembly library, optionally against the original ZIPs."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

from native_archive import (FIELDS, PROGRAMS, TRIPLE, audit_archive, dependencies,
                            hash_path, load_bundle, require)


def verify(folder, platform=None, sources=None):
    folder = folder.resolve(strict=True)
    meta = json.loads((folder / "NATIVE.json").read_bytes())
    target = meta["platform"]
    require(meta["schema"] == 1 and target in TRIPLE and meta["target"] == TRIPLE[target],
            "unknown target or format")
    require(platform in (None, target), "incorrect platform")
    table = folder / "MODULES.tsv"
    require(hash_path(table) == meta["modules_sha256"], "changed module table")
    # The Mathlib root has over 500 KiB of imports. All fields are constrained
    # identifiers or space-separated identifiers, so no CSV quoting is needed.
    lines = table.read_text(encoding="utf-8").splitlines()
    require(lines and lines[0].split("\t") == FIELDS, "bad column names")
    rows = [line.split("\t") for line in lines[1:]]
    members, programs, initializers, counts = {}, {}, {}, {}
    for row in rows:
        require(len(row) == len(FIELDS), "bad module row")
        mod, kind, pkg, name, init, checksum, imports = row
        require(re.fullmatch(r"[\w']+(\.[\w']+)*", mod) and re.fullmatch(r"[\w.-]+", pkg)
                and re.fullmatch(r"initialize_\w+", init) and re.fullmatch(r"[a-f0-9]{64}", checksum)
                and kind in ("sdk", "packages", "mathlib"), "bad module fields")
        require(imports == " ".join(sorted(set(imports.split()))), "unsorted or duplicate import")
        counts.setdefault(kind, Counter())[pkg] += 1
        if kind == "sdk" and mod in PROGRAMS:
            require(name == "programs/" + mod + ".o" and hash_path(folder / name) == checksum,
                    "invalid executable entry " + mod)
            programs[name] = checksum
        else:
            require(name == f"m{len(members):06}.o", "wrong member order")
            members[name], initializers[name] = checksum, init
    require(members and len(members) == meta["members"] and programs == meta["programs"]
            and counts == meta["counts"], "inconsistent inventory")
    require({p.relative_to(folder).as_posix() for p in (folder / "programs").iterdir()}
            == programs.keys(), "wrong programs directory")
    all_modules = {r[0] for r in rows}
    require(dependencies(rows, all_modules) == all_modules, "incomplete graph")
    closure = {k: len(dependencies(rows, [k])) for k in ("Init", "Std", "Lean", "Lake", "Mathlib")
               if k in all_modules}
    require(closure == meta["closure"], "changed dependency counts")
    library = folder / "libLeanAsm.a"
    require(hash_path(library) == meta["archive_sha256"], "changed library")
    with library.open("rb") as f:
        audit_archive(f, members, initializers)
    if sources:
        require(set(sources) == counts.keys(), "supply one ZIP per collection")
        entries, check = {}, {}
        for kind in ("sdk", "packages", "mathlib"):
            if kind in sources:
                load_bundle(sources[kind], kind, target, meta["headers"], None, entries, check, None)
        require(list(entries.values()) == rows and members == check, "library differs from exports")
    print(f"{target}: verified {len(members)} members, {len(programs)} programs, "
          f"{len(rows)} modules, {len(sources or {})} source ZIPs", flush=True)
    return meta, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--platform", choices=tuple(TRIPLE))
    keys = ("sdk", "packages", "mathlib")
    for key in keys:
        parser.add_argument("--" + key, type=Path)
    args = parser.parse_args()
    verify(args.folder, args.platform, {k: getattr(args, k) for k in keys if getattr(args, k)})


if __name__ == "__main__":
    main()
