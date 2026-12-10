#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Select pinned module archives by their compiled imports, then restore their .oleans."""

import argparse
from collections import deque
from graphlib import CycleError, TopologicalSorter
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
LEAN_COMMIT = "6caaee842e9495688c1567e78c0e68dbb96942aa"


def read_catalog():
    by_path = {}
    archives = set()
    for manifest in ("catalog-full-corpus.tsv", "cache-dependencies.tsv"):
        for line in (HERE / manifest).read_text(encoding="utf-8").splitlines():
            module, archive, digest = line.split("\t")
            if (not all(part and "/" not in part for part in module.split("."))
                    or not re.fullmatch(r"[0-9a-f]{16}\.ltar", archive)
                    or not re.fullmatch(r"[0-9a-f]{64}", digest)):
                raise ValueError(f"invalid row in {manifest}: {line!r}")
            key = module.replace(".", "/") + ".olean"
            if key in by_path or archive in archives:
                raise ValueError(f"duplicate module or archive in manifests: {module}, {archive}")
            by_path[key] = module, archive, digest
            archives.add(archive)
    return by_path


def snapshot(source, destination, expected_hash):
    # The reader and restorer share the exact bytes that passed the hash check,
    # even if concurrently downloaded files are replaced in the input directory.
    digest = hashlib.sha256()
    with source.open("rb") as src, destination.open("xb") as dst:
        while chunk := src.read(1 << 20):
            digest.update(chunk)
            dst.write(chunk)
    if digest.hexdigest() != expected_hash:
        raise ValueError(f"SHA-256 mismatch: {source}")


def imports(reader, archive):
    output = subprocess.check_output([reader, "--imports", archive]).decode("utf-8")
    if output and not output.endswith("\n"):
        raise ValueError(f"incomplete import record in {archive}")
    for line in output.split("\n")[:-1]:
        kind, path = line.split("\t")
        if (kind not in ("import", "runtime-only") or not path.endswith(".olean")
                or any(part in ("", ".", "..") for part in path.split("/"))):
            raise ValueError(f"invalid import record in {archive}: {line!r}")
        yield path


def select(roots, catalog, libdir, load_imports):
    """Return cached keys in dependency order and the referenced toolchain modules."""
    pending = deque(roots)
    graph = {}
    core = set()
    while pending:
        key = pending.popleft()
        if key in graph:
            continue
        if key not in catalog:
            raise ValueError(f"root is absent from the pinned cache manifests: {key}")
        children = []
        for child in load_imports(key):
            if child in catalog:
                children.append(child)
            elif child not in core:
                if not (libdir / child).is_file():
                    raise ValueError(f"{key} imports {child}, missing from cache manifests and toolchain")
                core.add(child)
        graph[key] = children
        pending.extend(children)
    try:
        return list(TopologicalSorter(graph).static_order()), core
    except CycleError as error:
        raise ValueError("import cycle: " + " -> ".join(error.args[1])) from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, required=True, help="directory of hash-named .ltar files")
    parser.add_argument("--lean", default="lean", help="official v4.19.0 Lean executable")
    parser.add_argument("--reader", type=Path, default=HERE.parent / "build/mathlib4/mathlib-ltar")
    sub = parser.add_subparsers(dest="action", required=True)
    listing = sub.add_parser("list", help="print selected rows from the pinned manifests")
    restore = sub.add_parser("restore", help="create a fresh import tree")
    restore.add_argument("destination", type=Path)
    for cmd in (listing, restore):
        cmd.add_argument("modules", nargs="+", metavar="MODULE")
    args = parser.parse_args()

    lean = shutil.which(args.lean)
    if not lean or subprocess.check_output([lean, "--githash"], text=True).strip() != LEAN_COMMIT:
        raise ValueError("expected the pinned official Lean v4.19.0 toolchain")
    libdir = Path(subprocess.check_output([lean, "--print-libdir"], text=True).strip()).resolve(strict=True)
    reader = args.reader.resolve(strict=True)
    catalog = read_catalog()
    keys = {row[0]: key for key, row in catalog.items()}
    roots = []
    for module in args.modules:
        if module not in keys:
            raise ValueError(f"unknown cached module: {module}")
        roots.append(keys[module])
    if args.action == "restore" and os.path.lexists(args.destination):
        raise ValueError(f"destination already exists: {args.destination}")
    with tempfile.TemporaryDirectory(prefix="mathlib-closure-") as tmp:
        work = Path(tmp)

        def load_imports(key):
            _, name, digest = catalog[key]
            staged = work / name
            snapshot(args.archives / name, staged, digest)
            return imports(reader, staged)

        selected, core = select(roots, catalog, libdir, load_imports)
        if args.action == "list":
            for key in selected:
                print("\t".join(catalog[key]))
        else:
            names = [catalog[key][1] for key in selected]
            subprocess.run([reader, "--restore-olean", args.destination.absolute(), *names],
                           cwd=work, check=True)
        print(f"{len(selected)} cached modules, {len(core)} distinct direct toolchain imports", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
