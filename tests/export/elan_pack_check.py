#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check both Elan packing profiles and optional builds on either host."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "windows"))
from elan_pack import REFERENCE, check_output, check_plan, expected
from rebuild_sdk import digest, hash_path, require
from elan_fixture import fixture


def verify(src, result, tests):
    ref = json.loads(REFERENCE.read_bytes())
    files = expected()
    require(Counter(Path(k).suffix for k in files) == {".rlib": 160, ".a": 2, ".o": 4, ".rsp": 1}
            and ref["objects"] == 609 and ref["offline_checks"] == 28, "bad input counts")
    code = (ROOT / "lean4/pack-elan.inc").read_text(encoding="ascii")
    sample, out = fixture()
    require(len(out) == 6 and digest(sample["ELAN.tsv"]) in code, "example profile mismatch")
    print("Elan table and sample profile checked")
    if src:
        src = src.resolve(strict=True)
        check_plan(src)
        require(not any(p.suffix.lower() in {".rlib", ".a", ".o", ".obj", ".exe", ".dll"}
                        for p in src.rglob("*")), "unexpected binary input")
        plan = (src / "ELAN.tsv").read_bytes()
        require(digest(plan) in code, "profile not compiled into packer")
        require(Counter(row[:1] for row in plan.splitlines()) ==
                {b"G": 148, b"C": 12, b"I": 2, b"O": 4, b"R": 1, b"M": 607},
                "wrong archive profile")
    if result:
        root = result.resolve(strict=True)
        check_output(root)
        got = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
        require(got - set(files) in (set(), {"elan.exe", "link.map"}), "unexpected output")
        if "elan.exe" in got or tests:
            require(hash_path(root / "elan.exe") == ref["executable"], "different Elan executable")
            print("Re-linked executable SHA-256 verified")
    if tests:
        require(hash_path(tests) == ref["tests"], "different offline CLI or proxy test results")
        print(ref["offline_checks"], "offline tests matched")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--result", type=Path)
    parser.add_argument("--tests", type=Path)
    args = parser.parse_args()
    if args.tests and not args.result:
        parser.error("--tests requires --result")
    verify(args.source, args.result, args.tests)
