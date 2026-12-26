#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit the assembly driver's Windows ZIP, restoration, relinks and two end-to-end tests."""
import argparse
import json
from pathlib import Path
from recovery_report import audit, canonical, hash_path, require


def builder_result(file, program, driver):
    test = json.loads(file.read_bytes())
    require(test["program"] == program and test["builder_sha256"] == driver,
            "builder or test program differs")
    calls = {t["test"]: t["exit"] for t in test["tests"]}
    require(len(calls) == len(test["tests"]) and test["runtime_inputs"] >= 262,
            "duplicate calls or too few runtime inputs")
    for key in ("recover COFF", "recover theory", "link recovered",
                "native Lean", "native C", "native ASM", "native recovered"):
        require(calls[key] == 0, "missing recovery step")
    require(calls["refuse existing folder"] == 1 and
            sum(k.startswith("reject invalid object ") and v == 1 for k, v in calls.items()) >= 6,
            "missing negative tests")
    return dict(record_sha256=hash_path(file), cases=len(calls), inputs=test["runtime_inputs"],
                exe_sha256=test["files"]["Program.exe"], exe_bytes=test["exe_bytes"],
                coff_sha256=test["normalized_coff_sha256"], output_sha256=test["reference_sha256"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("windows", "builder", "probe", "everything", "out"):
        p.add_argument("--" + key, type=Path, required=True)
    args = p.parse_args()
    driver = hash_path(args.builder)
    tests = {name: builder_result(getattr(args, name.lower()), name, driver)
             for name in ("Probe", "Everything")}
    reference = Path(__file__).with_name("ASSEMBLY-RESULTS.json")
    prev = reference.with_name("OBJECT-RESULTS.json")
    python = json.loads(prev.read_bytes())["results"]["Windows"]
    baseline = json.loads(reference.read_bytes())["results"]["Windows"]
    current = audit(args.windows, "Windows", baseline, driver)
    for key in ("functions", "instructions", "object_bytes", "objects"):
        require(current["totals"][key] == python["totals"][key], "census differs: " + key)
    for key in ("libLeanAsm", "identical_programs"):
        require(current[key] == python[key], "outputs differ: " + key)
    report = dict(schema=1, reference_sha256=hash_path(reference), previous_sha256=hash_path(prev),
                  result=current, tests=tests)
    with args.out.open("xb") as f:
        f.write(canonical(report))


if __name__ == "__main__":
    main()
