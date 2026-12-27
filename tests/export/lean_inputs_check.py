#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify the Windows dependency inventory and optional regenerated code sources."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "windows"))
from lean_inputs import inspect, sha
from lean_rebuild import profile
from link_assembly import require


def check(folder=None):
    report = json.loads(Path(__file__).with_name("LINK-CODE.json").read_bytes())
    keys = sorted(k for k in profile()["tools"] if k.startswith("lib/"))
    require(report["schema"] == 1 and len(keys) == report["files"] == 32, "input file count")
    require(report["code"] + report["data"] + report["import"] == report["members"] == 14001,
            "archive member count")
    require(report["code"] == 3041 and report["code_sections"] == 8700 and
            report["code_bytes"] == 9311852 and report["evex"] == 96926 and
            0 < report["code_bytes"] < report["object_bytes"] < report["input_bytes"] and
            re.fullmatch("[0-9a-f]{64}", report["index_sha256"]), "code inventory")
    asm = (ROOT / "lean4/image-inline.inc").read_text()
    records = asm.split("im_inline:\n")[1].split("im_inline_end:")[0].split("    # ")[1:]
    require(len(records) == report["inline_rejections"] == 14, "mixed object count")
    pins = set()
    for record in records:
        digest = "".join(re.findall(r"0x([0-9a-f]{2})", record))
        size = int(re.search(r"\.long (\d+)\n", record)[1])
        intervals = re.findall(r"\.long (\d+),(\d+),(IV_[A-Z]+)", record)
        require(len(digest) == 64 and digest not in pins and 0 < len(intervals) < 4, "data pin")
        pins.add(digest)
        last = 0
        for a, b, typ in intervals:
            width = {"IV_ASCII": 1, "IV_LONG": 4, "IV_QWORD": 8, "IV_EXT": 10, "IV_PAD": 2}[typ]
            require(last <= int(a) < int(b) <= size and (int(b)-int(a)) % width == 0, "data range")
            last = int(b)
    if folder:
        index = (folder / "CODE.tsv").read_bytes()
        require(sha(index) == report["index_sha256"] and
                json.loads((folder / "CODE.json").read_bytes()) == report, "export changed")
        count = Counter()
        files = set()
        for row in index.decode("ascii").splitlines()[1:]:
            key, pos, name, digest, source, wanted = row.split("\t")
            require(key in keys and pos.isdigit() and name and re.fullmatch(r"u\d{5}\.s", source)
                    and source not in files, "index entry")
            files.add(source)
            text = (folder / source).read_bytes()
            require(sha(text) == wanted, "modified source " + source)
            marks = re.findall(rb"^([0-9a-f]{8})\t\.(?:code |endcode\b)", text, re.M)
            spans = [(int(a, 16), int(b, 16)) for a, b in zip(marks[::2], marks[1::2])]
            first = inspect(text, spans, count)
            require(bool(first) == (digest in pins), "inline classification " + source)
            pins.discard(digest)
            count["code_sections"] += len(spans)
            count["code_bytes"] += sum(b-a for a, b in spans)
            count["text_bytes"] += len(text)
        require(not pins and len(files) == report["code"] and
                files == {p.name for p in folder.glob("*.s")}, "source list")
        for key in ["code_sections", "code_bytes", "text_bytes", "instruction_rows", "typed_rows", "evex"]:
            require(count[key] == report[key], "different " + key)
    print("Windows link dependency profile OK" + (" and source inventory OK" if folder else ""))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path)
    check(parser.parse_args().sources)
