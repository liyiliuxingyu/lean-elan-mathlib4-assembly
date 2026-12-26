#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the portable tool's archive, rebuilt native library and relinked EXEs."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile

from recovery_report import audit, canonical, hash_path, require
from assembly_only import catalog


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("windows", "exe", "reference", "out"):
        p.add_argument("--" + key, type=Path, required=True)
    args = p.parse_args()
    driver = hash_path(args.exe)
    baseline = Path(__file__).with_name("ASSEMBLY-RESULTS.json")
    original = json.loads(baseline.read_bytes())["results"]["Windows"]
    previous = baseline.with_name("NATIVE-RECOVERY.json")
    ref = json.loads(previous.read_bytes())["result"]
    require(hash_path(args.reference) == ref["archive_sha256"], "wrong reference ZIP")
    folder = args.windows
    current = audit(folder, "Windows", original, driver)
    for key in ("totals", "sample", "libLeanAsm", "identical_programs"):
        require(current[key] == ref[key], "portable result differs: " + key)
    # audit() verified the actual bytes of every module against the manifest.
    # Match that manifest to the independently produced, pinned source archive.
    with ZipFile(folder / "LeanAsm-Windows-x64-FromObjects.zip") as actual, ZipFile(args.reference) as old:
        a_meta, a_rows, a_spec = catalog(actual)
        b_meta, b_rows, b_spec = catalog(old)
        require((a_meta, a_rows, a_spec["sources"]) == (b_meta, b_rows, b_spec["sources"]),
                "different recovered assembly")
    report = dict(schema=1, reference_sha256=hash_path(baseline), previous_sha256=hash_path(previous),
                  same_sources=len(a_spec["sources"]), portable_bytes=args.exe.stat().st_size,
                  result=current)
    with args.out.open("xb") as f:
        f.write(canonical(report))


if __name__ == "__main__":
    main()
