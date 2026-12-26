#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit a source rebuild against independent module exports and reduce the results."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "windows"))
from private_check import selected
from rebuild_objects import COUNTS, NAMES, inventory
from rebuild_sdk import hash_path, record, require
from verify_native import verify


def read(path):
    return json.loads(path.read_bytes())


def summary(args):
    sources, reports, stages = {}, {}, {}
    for kind, count in COUNTS.items():
        folder = getattr(args, kind)
        report = read(folder / "RECOMPILED.json")
        filename = f"{NAMES[kind]}-{args.platform.capitalize()}-x64.zip"
        src, old = folder / filename, args.reference / filename
        require(not src.samefile(old) and report["kind"] == kind and report["modules"] == count
                and report["identical_zip"] and hash_path(src) == report["archive"] == hash_path(old),
                "expected separate byte-identical ZIPs: " + kind)
        meta, refs = inventory(src, kind, args.platform)
        require(meta["index_sha256"] == report["index"] and len(refs) == count and
                all(report[k] == meta[k] for k in ("total_bytes", "public_functions")) and
                all(r["direct_sha256"] == r["object_sha256"] for r in refs.values()),
                "different exports: " + kind)
        sources[kind] = src
        stages[kind] = report.pop("inputs")
        reports[kind] = report
    require(stages["packages"] == stages["mathlib"] and
            stages["sdk"]["graph"] == stages["mathlib"]["graph"], "incompatible source stages")
    native, rows = verify(args.native, args.platform, sources)
    require(len(rows) == sum(COUNTS.values()) and len(native["programs"]) == 5 and
            native["members"] + 5 == len(rows), "incomplete native build")
    data = dict(schema=1, platform=args.platform, modules=len(rows), archives=reports,
                native={k: native[k] for k in ("archive_sha256", "modules_sha256", "members", "programs", "target")})
    if args.platform == "windows":
        require(all((args.kit, args.test, args.diff, args.private)), "provide Windows comparison reports")
        path = args.kit / "OFFLINE.json"
        kit, check = read(path), read(args.test)
        origin = kit["source_rebuild"]
        require(kit["modules"] == len(rows) and
                origin["graph"] == stages["sdk"]["graph"] == native["modules_sha256"] and
                origin["compiler"] == stages["sdk"]["compiler"] and
                stages["sdk"]["archive"] == reports["sdk"]["archive"] and
                origin["sdk"] == stages["mathlib"]["sdk"] and
                all(stages["mathlib"]["sources"][k] == reports[k]["index"] for k in ("packages", "mathlib"))
                and hash_path(args.native / "NATIVE.json") == kit["files"]["reports/NATIVE.json"] and
                check["kit_manifest"] == hash_path(path) and check["revision"] == kit["revision"] and
                check["inputs"] == 264 and len(check["checks"]) == 19, "wrong offline kit")
        diff, audit = read(args.diff), read(args.private)
        require(diff["modules"] == COUNTS["packages"] + COUNTS["mathlib"] and
                set(selected(diff)) == audit["files"].keys() and audit["comparison"] == hash_path(args.diff)
                and audit["compiler"] == kit["files"]["bin/lean.exe"], "wrong module comparison")
        for name, item in audit["files"].items():
            require(item["reference"] != item["rebuilt"] == kit["files"]["lib/lean/" + name],
                    "different private file " + name)
        for field in ("constants", "theorems"):
            require(sum(r[field] for r in audit["files"].values()) == audit["totals"][field],
                    "incorrect comparison totals")
        data.update(source_rebuild=origin, libraries=diff, private_declarations=audit,
                    offline=dict(manifest=check["kit_manifest"], inputs=check["inputs"], checks=len(check["checks"])))
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--platform", choices=("windows", "linux"), required=True)
    for key in ("reference", "sdk", "packages", "mathlib", "native", "out"):
        p.add_argument("--" + key, type=Path, required=True)
    for key in ("kit", "test", "diff", "private"):
        p.add_argument("--" + key, type=Path)
    args = p.parse_args()
    require(not args.out.exists(), "provide a new output file")
    result = summary(args)
    record(args.out, result)
    print("Verified", args.platform, result["modules"], "regenerated modules", hash_path(args.out))
