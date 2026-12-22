#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify full replay reports from disk and compare per-root rows and diagnostics."""
import argparse
import json
from pathlib import Path

from replay import ROOTS, inventory, merge, record, require, sha, validate


def read(folder, expected, catalog_sha):
    """Recompute every aggregate from the driver output and the external inventory."""
    summary = json.loads((folder / "RESULT.json").read_bytes())
    signature = summary["inputs"]
    require(signature["inventory"] == catalog_sha, "different external inventory")

    def case(key, roots):
        rows, meta = validate(folder / (key + ".tsv"), folder / (key + ".log"),
                              expected, key, roots, signature)
        require(meta == json.loads((folder / (key + ".json")).read_bytes()),
                "stale per-run report " + key)
        return rows, meta

    _, controls = case("Controls", ("--self-test",))
    groups = {tag: case(tag, roots) for tag, roots in ROOTS.items()}
    buf, libraries, totals = merge(groups, expected)
    coverage = folder / "COVERAGE.tsv"
    require(coverage.read_bytes() == buf, "coverage report disagrees with driver output")
    rebuilt = dict(inputs=signature, controls=controls, libraries=libraries, totals=totals,
                   runs={k: r[1] for k, r in groups.items()}, coverage_sha256=sha(coverage))
    require(rebuilt == summary, "inconsistent full summary")
    return summary


def compare(folders, expected, catalog_sha):
    require(len(set(folders)) == len(folders) >= 2, "choose separate replay report folders")
    records = [read(p, expected, catalog_sha) for p in folders]
    files = ["COVERAGE.tsv"] + [tag + ext for tag in ("Controls", *ROOTS)
                                for ext in (".tsv", ".log")]
    for name in files:
        baseline = (folders[0] / name).read_bytes()
        for p in folders[1:]:
            require((p / name).read_bytes() == baseline, "different replay output: " + name)
    first = records[0]
    return dict(schema=1, inventory=catalog_sha, totals=first["totals"], libraries=first["libraries"],
                reports=[dict(result=sha(p / "RESULT.json"), inputs=r["inputs"])
                         for p, r in zip(folders, records)],
                identical_files={n: sha(folders[0] / n) for n in files},
                runs={k: {key: value for key, value in meta.items() if key != "inputs"}
                      for k, meta in first["runs"].items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modules", type=Path, required=True, help="trusted MODULES.tsv")
    parser.add_argument("--out", type=Path, required=True, help="new comparison JSON")
    parser.add_argument("reports", nargs="+", type=Path)
    args = parser.parse_args()
    require(not args.out.exists(), "choose an unused output file")
    paths = [p.resolve(strict=True) for p in args.reports]
    data = compare(paths, inventory(args.modules), sha(args.modules))
    record(args.out, data)
    print("Matched", len(data["identical_files"]), "files across", len(paths), "runs", data["totals"])
