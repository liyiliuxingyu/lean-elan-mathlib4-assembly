#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reduce complete local SDK build and kernel reports to a path-free summary."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "windows"))
import compare_replay
from rebuild_sdk import hash_path, record, require
from replay import ROOTS, inventory, merge, validate


def read(path):
    return json.loads(path.read_bytes())


def summary(args):
    table, catalog = inventory(args.modules), hash_path(args.modules)
    base = compare_replay.read(args.baseline, table, catalog)
    sdk = {k: row for k, row in table.items() if row[0] == "LeanSDK"}
    expected = {k: v for k, v in ROOTS.items() if k != "Mathlib"}
    stage = read(args.stage / "RESULT.json")
    inputs = read(args.stage / "STAGE.json")
    archive = read(args.regenerated / "RECOMPILED.json")
    check = read(args.relinked / "RESULT.json")
    diff = read(args.diff)
    require(stage["modules"] == stage["rebuilt"] == stage["matched_c"] ==
            len(sdk) == diff["modules"] == check["sdk_modules"] == archive["modules"] == 2890 and
            not (stage["changed_c"] or stage["failed"] or stage["blocked"]), "incomplete SDK")
    require(inputs == archive["inputs"] and inputs["archive"] == archive["archive"] ==
            check["sdk_archive"] and archive["identical_zip"] and
            stage["build_root"] == check["sdk_root"] and check["plain"] == inputs["compiler"],
            "mixed SDK build reports")
    same = sum(diff["raw_identical"].values())
    header = sum(diff["only_version_or_commit"].values())
    other = len(diff["other_differences"])
    require(same + header + other == diff["files"] == check["compiler_files"], "bad cache counts")
    wanted = [["prefix", 0], ["version", 0], ["compile", 0], ["run", 0], ["reject", 1]]
    require(check["cases"] == {"plain": wanted, "utf8": wanted}, "incomplete compiler tests")
    for kind in ("plain", "utf8"):
        require(hash_path(args.relinked / kind / "Bootstrap.c") == check["bootstrap_c"],
                "changed Bootstrap.c")

    result = read(args.replay / "RESULT.json")
    sig = result["inputs"]
    require(sig["stage"] == check["sdk_root"] and sig["inventory"] == catalog and
            result["compiler"] == check["plain"], "different SDK replay inputs")
    groups = {}
    matched = {}
    for name, roots in {"Controls": ("--self-test",), **expected}.items():
        f, log = (args.replay / (name + k) for k in (".tsv", ".log"))
        rows, data = validate(f, log, sdk, name, roots, sig)
        require(data == read(args.replay / (name + ".json")), "bad group report")
        if name == "Controls":
            require(result["controls"] == data, "unexpected controls")
        else:
            groups[name] = rows, data
        for file in (f, log):
            require(file.read_bytes() == (args.baseline / file.name).read_bytes(),
                    "different replay: " + file.name)
            matched[file.name] = hash_path(file)
    buf, libs, totals = merge(groups, sdk)
    coverage = args.replay / "COVERAGE.tsv"
    require(coverage.read_bytes() == buf and hash_path(coverage) == result["coverage_sha256"] and
            result["libraries"] == libs and result["runs"] == {n: g[1] for n, g in groups.items()}
            and result["totals"] == totals == base["libraries"]["LeanSDK"], "inconsistent SDK replay")
    return dict(schema=1, inventory=catalog, sdk=inputs, build=stage["build_root"],
                matched_c=stage["matched_c"], sdk_zip_identical=archive["identical_zip"],
                cache_files=dict(total=diff["files"], identical=same, header_only=header,
                                 other=other, versions=diff["versions"]),
                second_generation={k: check[k] for k in ("plain", "utf8", "native", "bootstrap_c", "cases")},
                replay=dict(sdk=totals, sdk_coverage=result["coverage_sha256"], identical=matched,
                            full_baseline=base["totals"], full_coverage=base["coverage_sha256"],
                            mathlib_group=base["runs"]["Mathlib"]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("modules", "baseline", "stage", "regenerated", "relinked", "diff", "replay", "out"):
        p.add_argument("--" + name, type=Path, required=True)
    cfg = p.parse_args()
    require(not cfg.out.exists(), "use a new output file")
    result = summary(cfg)
    record(cfg.out, result)
    print("Verified SDK results", result["replay"]["sdk"], hash_path(cfg.out))
