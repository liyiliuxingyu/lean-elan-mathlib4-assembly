#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Negative controls for a small export archive. Never run any code from the ZIP."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from assembly_export import canonical, digest, require
from bundle_export import verify
from verify_export import paired


def negative(path):
    verify(path)
    with zipfile.ZipFile(path) as base:
        require(sum(i.file_size for i in base.infolist()) < 100_000_000, "use a sample ZIP")
        members = {p: base.read(p) for p in base.namelist()}
    good = json.loads(members["BUILD.json"])
    first = next(p[:-2] for p in members if p.endswith(".o"))
    cases = []
    for ext in (".lean", ".c", ".s", ".o", ".disasm.txt"):
        key = first + ext
        cases.append((key, {key: members[key][:-1]}))
    cases += [("extra", {"unexpected": b"extra"}), ("missing", {first + ".s": None}),
              ("case collision", {first + ".O": members[first + ".o"]}),
              ("wrong totals", {"BUILD.json": canonical({**good, "public_functions": -1})})]
    for name in ("SYMBOLS.tsv", "INDEX.tsv", "index.html"):
        if name == "index.html":
            # A new checksum must not conceal an inconsistent search result.
            tag = b'"modules":[["'
            wrong = members[name].replace(tag, tag + b"Incorrect.", 1)
        else:
            wrong = members[name].replace(b"\n", b"\nBad.", 1)
        require(wrong != members[name], name)
        changed = {**good, "extra": {**good["extra"], name: digest(wrong)}}
        if name == "INDEX.tsv":
            changed["index_sha256"] = digest(wrong)
        cases.append((name, {name: wrong, "BUILD.json": canonical(changed)}))
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "sample.zip"
        for label, diff in cases:
            with zipfile.ZipFile(target, "w") as f:
                for name, data in {**members, **diff}.items():
                    if data is not None:
                        f.writestr(name, data)
            try:
                verify(target)
            except (ValueError, KeyError):
                continue
            raise AssertionError(label)
    try:
        paired(path, path)
    except ValueError as err:
        require("Windows and Linux" in str(err), str(err))
    else:
        raise AssertionError("two exports for the same target")
    print(f"PASS: rejected {len(cases)} damaged ZIPs and a same-platform pair")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sample", type=Path)
    negative(parser.parse_args().sample)
