#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare regenerated Windows module artifacts to a copied reference tree."""
import argparse
from collections import Counter
import json
from pathlib import Path

from rebuild_sdk import digest, record, require, stable


def identity(buf):
    require(buf[:7] == b"olean\x05\x00" and len(buf) >= 80, "invalid compacted region header")
    return buf[7:40].split(b"\0", 1)[0].decode() + " " + buf[40:80].decode()


def compare(stage, ref):
    states = {}
    counts = Counter()
    matching = Counter()
    payload = Counter()
    different = []
    versions = set()
    for stamp in sorted((stage / "state").glob("*.json")):
        data = json.loads(stamp.read_bytes())
        states[stamp.stem] = digest(stable(data))
        for ext, checksum in data["hashes"].items():
            if ext == ".c":
                continue
            key = stamp.stem.replace(".", "/") + ext
            src = (stage / "lib/lean" / key).read_bytes()
            require(digest(src) == checksum, "stage output changed " + key)
            counts[ext] += 1
            dst = (ref / key).read_bytes()
            if src == dst:
                matching[ext] += 1
            elif ext != ".ilean":
                versions.add((identity(src), identity(dst)))
                # Report the true raw comparison first. Count a metadata-only
                # difference separately, without rewriting either input.
                if src[:7] == dst[:7] and src[80:] == dst[80:]:
                    payload[ext] += 1
                else:
                    different.append(key)
            else:
                different.append(key)
    report = json.loads((stage / "RESULT.json").read_bytes())
    require(report["modules"] == report["rebuilt"] == len(states) > 0 and
            report["build_root"] == digest(stable(states)), "incomplete stage")
    return dict(files=sum(counts.values()), modules=len(states), counts=counts, raw_identical=matching,
                only_version_or_commit=payload, versions=sorted(versions), other_differences=different)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage", type=Path, required=True)
    p.add_argument("--reference", type=Path, required=True, help="copied lib/lean")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    require(not args.out.exists(), "choose a new report path")
    output = compare(args.stage.resolve(strict=True), args.reference.resolve(strict=True))
    record(args.out, output)
    print(output["files"], "files,", sum(output["raw_identical"].values()), "identical,",
          sum(output["only_version_or_commit"].values()), "header only,",
          len(output["other_differences"]), "other differences")
