#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check typed module source, including the archived table order, on either host."""
import argparse
from pathlib import Path
import tempfile

from fixed_check import check, check_images, run, verify
from elan_fixture import write
from pack_fixture import image_fixture


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repack", type=Path)
    parser.add_argument("reloc", type=Path)
    a = parser.parse_args()
    exe, tool = (p.resolve(strict=True) for p in (a.repack, a.reloc))
    check(b"lean-repack" in run(exe, "--help").stdout)
    with tempfile.TemporaryDirectory() as folder:
        base = Path(folder)
        for platform in ["windows", "linux"]:
            root = base / platform
            root.mkdir()
            verify(exe, root, platform, typed=True)
            for name, text in image_fixture(platform, typed=True)[0].items():
                if not name.endswith(".s"):
                    continue
                source = root / name
                source.write_bytes(text)
                obj = source.with_suffix(".o")
                run(tool, "build", source, obj)
                run(tool, "check", obj, source)
            # Old image listings are a different format even for the same object.
            old = root / "old"
            old.mkdir()
            for name, data in image_fixture(platform)[0].items():
                (old / name).write_bytes(data)
            reject = root / "reject"
            run(exe, "--archive", old, reject, fail=True)
            check(not reject.exists())
        check_images(exe, base, typed=True)
        # This executable accepts only the full typed standalone Elan plan.
        write(base / "old-plan")
        run(exe, "--check-elan", base / "old-plan", fail=True)
        run(exe, "--elan", base / "old-plan", base / "rejected", fail=True)
        check(not (base / "rejected").exists())
        print("PASS typed archives, four standalone listings and legacy format refusals")


if __name__ == "__main__":
    main()
