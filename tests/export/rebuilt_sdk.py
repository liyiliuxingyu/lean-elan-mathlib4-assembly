#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run a fresh SDK without the installed SDK, then replay every SDK module."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "windows"))
from rebuild_mathlib import check_sdk, read_graph
from rebuild_sdk import environment, hash_path, record, require, wait_memory
from replay import ROOTS, inventory, merge, run_case, write


def smoke(exe, root, out, reserve):
    env = environment(out)
    env.update(PATH=str(Path(env["SystemRoot"]) / "System32"))
    (out / "tmp").mkdir(exist_ok=True)
    cases = []

    def run(name, argv, code, expected):
        wait_memory(reserve)
        res = subprocess.run([exe, "-j1", *argv], cwd=out, env=env, capture_output=True,
                             timeout=1800, stdin=subprocess.DEVNULL,
                             creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW)
        report = res.stdout + res.stderr
        write(out / (name + ".txt"), report)
        require(res.returncode == code and expected in report, f"{name} failed: {report[-300:]!r}")
        cases.append([name, code])
        return res.stdout

    p = run("prefix", ["--print-prefix"], 0, b"")
    require(Path(p.decode().strip()).samefile(root), "loaded incorrect SDK")
    write(out / "prefix.txt", b"Verified isolated prefix\n")
    run("version", ["--version"], 0, b"4.39.0-nightly-2026-12-19")
    write(out / "Bootstrap.lean", (HERE / "Bootstrap.lean").read_bytes())
    write(out / "Rejected.lean", (HERE / "Rejected.lean").read_bytes())
    run("compile", ["-o", "Bootstrap.olean", "-c", "Bootstrap.c", "Bootstrap.lean"], 0, b"")
    require(b"initialize_Bootstrap" in (out / "Bootstrap.c").read_bytes() and
            (out / "Bootstrap.olean").stat().st_size, "missing compiler outputs")
    data = run("run", ["--run", "Bootstrap.lean", "4294967296"], 0, b"4294967338")
    require(data.strip() == b"4294967338", "wrong run result")
    run("reject", ["Rejected.lean"], 1, b"Type mismatch")
    return cases


def main(args):
    stage, driver, modules = (a.resolve(strict=True) for a in (args.stage, args.exe, args.modules))
    out = args.out.resolve()
    for path in (stage, driver.parent, args.native.resolve()):
        require(not out.is_relative_to(path), "use separate test output")
    out.mkdir(exist_ok=True, parents=True)
    sdk, _, _, graph = read_graph(args.native)
    exe, sdk_hash = check_sdk(stage, sdk, graph)
    table = inventory(modules)
    expected = {k: table[k] for k in sdk}
    require(all(t[0] == "LeanSDK" for t in expected.values()), "inventory mismatch")
    signature = dict(exe=hash_path(driver), stage=sdk_hash, inventory=hash_path(modules))
    link = json.loads((driver.parent / "LINK.json").read_bytes())
    require(signature["exe"] == link["files"][driver.name], "replay executable mismatch")
    tests = smoke(exe, stage, out, args.reserve_mib)
    print("Passed", len(tests), "isolated compiler tests", flush=True)
    cfg = out, driver, stage, expected, signature, args.reserve_mib
    _, controls = run_case("Controls", ("--self-test",), cfg)
    groups = {k: run_case(k, roots, cfg) for k, roots in ROOTS.items() if k != "Mathlib"}
    data, libraries, totals = merge(groups, expected)
    write(out / "COVERAGE.tsv", data)
    record(out / "RESULT.json", dict(inputs=signature, compiler=hash_path(exe), smoke=tests,
           coverage_sha256=hash_path(out / "COVERAGE.tsv"), controls=controls, totals=totals,
           libraries=libraries, runs={k: r[1] for k, r in groups.items()}))
    print("Rebuilt SDK verified:", totals, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("stage", "native", "modules", "exe", "out"):
        parser.add_argument("--" + key, required=True, type=Path)
    parser.add_argument("--reserve-mib", type=int, default=0)
    main(parser.parse_args())
