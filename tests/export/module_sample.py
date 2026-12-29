#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Create a four-entry offline ZIP matching the small native extractor self-test."""
import argparse
from hashlib import sha256
import io
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "linux"))
from elf_fixture import sample, SOURCE  # noqa: E402
from module_catalog import COLUMNS, Stream, catalog_line  # noqa: E402

PREFIX = "LeanAsm-Example-x64/"
STEM = "modules/m0000/m000000"


def make(listing, method=3):
    payload = [SOURCE, sample(), listing]
    index = (COLUMNS + "\tpath\n" + catalog_line(
        ["Demo.Unit", "sdk", "fixture", *map(len, payload), *(sha256(x).hexdigest() for x in payload),
         7, 2, STEM]) + "\n").encode("ascii")
    data = io.BytesIO()
    with zipfile.ZipFile(Stream(data), "w") as z:
        for k, v in [(STEM+".s", SOURCE), (STEM+".o", sample()), (STEM+".txt", listing), ("INDEX.tsv", index)]:
            z.writestr(zipfile.ZipInfo(PREFIX + k), v, compress_type=zipfile.ZIP_DEFLATED, compresslevel=method)
    return data.getvalue(), index


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    listing = (ROOT / "tests/export/Demo-ELF.txt").read_text(encoding="ascii").encode("ascii")
    data, index = make(listing)
    with a.output.open("xb") as f:
        f.write(data)
    print(sha256(index).hexdigest(), "INDEX.tsv", len(index))
    print(sha256(data).hexdigest(), a.output.name, len(data))


if __name__ == "__main__":
    main()
