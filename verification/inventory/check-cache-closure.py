#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare both archive lists against Mathlib 4.19.0's source import closure."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CORPUS = HERE.parents[1] / "mathlib4"
LEAN_COMMIT = "6caaee842e9495688c1567e78c0e68dbb96942aa"
MATHLIB_COMMIT = "c44e0c8ee63ca166450922a373c7409c5d26b00b"


def require_revision(command, expected):
    actual = subprocess.check_output(command, text=True).strip()
    if actual != expected:
        raise SystemExit(f"{' '.join(map(str, command))} returned {actual}, expected {expected}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lean", type=Path, help="path to the official Lean executable")
    parser.add_argument("mathlib", type=Path, help="pinned Mathlib source checkout")
    parser.add_argument("--packages", type=Path, help="directory holding the manifest's checkouts (default: MATHLIB/.lake/packages)")
    parser.add_argument("--emit", action="store_true", help="print verified module and archive ID pairs as TSV")
    args = parser.parse_args()
    lean = args.lean.resolve()
    source = args.mathlib.resolve()
    packages = (args.packages or source / ".lake/packages").resolve()

    require_revision([lean, "--githash"], LEAN_COMMIT)
    require_revision(["git", "-C", source, "rev-parse", "HEAD"], MATHLIB_COMMIT)
    source_dirs = [source]
    for package in json.loads((source / "lake-manifest.json").read_text())["packages"]:
        checkout = packages / package["name"]
        require_revision(["git", "-C", checkout, "rev-parse", "HEAD"], package["rev"])
        source_dirs.append(checkout)

    with tempfile.TemporaryDirectory() as work:
        build = Path(work)
        (build / "Cache").mkdir()
        env = dict(os.environ, LEAN_PATH=work, LEAN_SRC_PATH=os.pathsep.join(map(str, source_dirs)))
        for module in ("Lean", "IO", "Hashing"):
            stem = Path("Cache") / module
            subprocess.run([lean, "-o", (build / stem).with_suffix(".olean"), stem.with_suffix(".lean")],
                           cwd=source, env=env, check=True)
        output = subprocess.check_output([lean, "--run", HERE / "CacheInventory.lean"],
                                         cwd=source, env=env, text=True)
    actual = sorted(output.splitlines())
    expected = []
    for filename in ("catalog-full-corpus.tsv", "cache-dependencies.tsv"):
        for row in (CORPUS / filename).read_text().splitlines():
            module, archive, _ = row.split("\t")
            expected.append(f"{module}\t{archive}")
    if actual != sorted(expected):
        differing = sorted(set(actual).symmetric_difference(expected))
        raise SystemExit(f"cache closure differs ({len(actual)} computed, {len(expected)} recorded): {differing[:8]}")
    if args.emit:
        print("\n".join(actual))
    print(f"{len(actual)} module/archive pairs match the stock Cache.Hashing output", file=sys.stderr)


if __name__ == "__main__":
    main()
