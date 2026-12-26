#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the portable assembler receipt, all objects, archive and relinked programs."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile

from recovery_report import audit, canonical, hash_path, require
from assembly_only import cached_object, catalog


def main():
    p = argparse.ArgumentParser(description=__doc__)
    platform = p.add_mutually_exclusive_group(required=True)
    platform.add_argument("--windows", type=Path, help="folder containing cache, one, Native and Linked")
    platform.add_argument("--linux", type=Path, help="folder containing cache, one, Native and Linked")
    for key in ("exe", "archive", "out"):
        p.add_argument("--" + key, type=Path, required=True)
    args = p.parse_args()
    folder = args.windows or args.linux
    target = "Windows" if args.windows else "Linux"
    previous = Path(__file__).with_name("PORTABLE-" + target.upper() + ".json")
    ref = json.loads(previous.read_bytes())["result"]
    require(hash_path(args.archive) == ref["archive_sha256"], "wrong source archive")
    cache = folder / "cache"
    receipt = json.loads((cache / "ASSEMBLED.json").read_bytes())
    with ZipFile(args.archive) as z:
        meta, rows, spec = catalog(z)
    totals = ref["totals"]
    expected = dict(schema=1, platform=target.lower(), source_sha256=ref["archive_sha256"],
                    assembler_sha256=hash_path(args.exe), modules_sha256=meta["modules_sha256"],
                    expected_library_sha256=ref["libLeanAsm"]["sha256"], objects=len(rows),
                    assembly_bytes=totals["assembly_bytes"], object_bytes=totals["object_bytes"])
    require(expected == receipt and spec["recovery"]["builder_sha256"] == ref["builder_sha256"],
            "assembler receipt mismatch")
    n = 0
    for row in rows:
        checksum = row[5]
        item = cache / checksum[:2] / (checksum + ".o")
        require(item.resolve().is_relative_to(cache.resolve()), "external object")
        data = cached_object(item, checksum, row[0])
        require(data is not None, "missing object: " + row[0])
        n += len(data)
    require(n == totals["object_bytes"], "object bytes mismatch")
    original = json.loads(previous.with_name("ASSEMBLY-RESULTS.json").read_bytes())["results"][target]
    result = audit(folder, target, original, ref["builder_sha256"], args.archive)
    require(result == ref, "portable assembly result differs from independent LLVM assembly")
    report = dict(schema=1, reference_sha256=hash_path(previous), assembler_bytes=args.exe.stat().st_size,
                  receipt=receipt, result=result)
    with args.out.open("xb") as f:
        f.write(canonical(report))
    print(target, len(rows), "objects verified", receipt["assembler_sha256"])


if __name__ == "__main__":
    main()
