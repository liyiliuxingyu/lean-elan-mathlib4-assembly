#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Read back an export ZIP. No compiler, SDK, extraction or execution needed."""
from argparse import ArgumentParser
import csv
import io
from pathlib import Path
import zipfile
from assembly_export import require
from bundle_export import verify


def paired(first, second):
    """Require the same SDK + inputs and a distinct target for each archive."""
    builds = [verify(first), verify(second)]
    a, b = builds
    require({a["platform"], b["platform"]} == {"linux", "windows"}, "expected Windows and Linux")
    require(a["kind"] == b["kind"] and a["counts"] == b["counts"], "different collections")
    for key in ("toolchain", "headers", "clang", "objdump"):
        require(a["configuration"][key] == b["configuration"][key], "different " + key)

    def read_inputs(path):
        with zipfile.ZipFile(path) as z:
            table = csv.DictReader(io.StringIO(z.read("INDEX.tsv").decode()), delimiter="\t")
            return {r["module"]: (r["package"], r["initializer"], r["lean_sha256"], r["c_sha256"])
                    for r in table}

    left, right = read_inputs(first), read_inputs(second)
    require(left == right, "different Lean or C inputs, modules or initialization symbols")
    print(f"paired {len(left)} {a['kind']} modules: equal inputs and initializers, Windows and Linux")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path, nargs="+")
    parser.add_argument("--pair", action="store_true", help="compare the sources of two target ZIPs")
    args = parser.parse_args()
    if args.pair:
        if len(args.archives) != 2:
            parser.error("--pair expects exactly two archives")
        paired(*args.archives)
    else:
        for archive in args.archives:
            verify(archive)
