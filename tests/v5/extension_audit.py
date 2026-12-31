#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit a bounded assembly extension against a pinned predecessor and six Lean import groups."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess

from propext import MODE, NOTICE
from propext_package import TAGS, require
from verify_propext import GROUPS, ROOTS, collect, modules, reference, run
from verify_sharing import policies, verify


def targets(folder, manifest):
    path = Path(__file__).parent / folder
    verify(path/"results.json", manifest)
    info = json.loads((path/"results.json").read_bytes())
    verify(path/"Gains.tsv", info["sha256"]["gains"])
    gains = {}
    with (path/"Gains.tsv").open(encoding="utf-8", newline="") as f:
        rows = csv.DictReader(f, delimiter="\t")
        require(rows.fieldnames == ["package", "module", "theorem", "status", "previous_phase",
                                    "previous_limit", "previous_detail", "query", "exit"], "gain header")
        for row in rows:
            key = row["module"], row["theorem"]
            require(key not in gains and row["status"] in TAGS[::3], key)
            query = re.sub(r"(^|\.)#([0-9]+)(?=\.|$)", r"\1\2", key[1])
            require(query == row["query"] and row["exit"] == ("0" if row["status"] == "checked" else "4"), key)
            gains[key] = row
    expected = info["gains"]
    require(len(gains) == expected["records"] and len({k[0] for k in gains}) == expected["modules"],
            "gain coverage")
    require(Counter(g["status"] for g in gains.values()) == expected["by_status"], "gain counts")
    require(Counter(g["previous_limit"] for g in gains.values()) == expected["previous_reason"], "limits")
    return info, gains


def survey(strict, direct, packed, old, gains, info):
    hashes = info["sha256"]
    verify(packed, hashes["direct"])
    require(packed.read_bytes() == direct.read_bytes(), "packed/mapped difference")
    counts, answers, found, limits = Counter(), {}, set(), Counter()
    current = policies(strict, direct, (hashes["strict"], hashes["direct"]))
    if old:
        previous = policies(*old, (info["previous"]["strict_sha256"], info["previous"]["direct_sha256"]))
        pairs = zip(current, previous, strict=True)
    else:
        pairs = ((x, None) for x in current)
    for (key, status, details), prior in pairs:
        counts[status] += 1
        if prior:
            require(prior[0] == key, key)
            if prior[1] != status:
                require(prior[1] == "unsupported" and key in gains, (prior, status))
                row = gains[key]
                require(prior[2] == [row[k] for k in ("previous_phase", "previous_limit", "previous_detail")], prior)
            else:
                require(key not in gains, key)
        if key in gains:
            require(key not in found and gains[key]["status"] == status, key)
            found.add(key)
        if status == "unsupported":
            limits[details[1]] += 1
        else:
            encoded = tuple(x.encode() for x in key)
            require(encoded not in answers, key)
            answers[encoded] = status.encode()
    require(found == gains.keys() and len(answers) == info["official"]["matched"], "missing theorem")
    require(counts == Counter(info["status"]) and sum(counts.values()) == 585804 and counts["rejected"] == 0, counts)
    require(limits == info["unsupported"], limits)
    print("PASS two policies, 12120 modules, 585804 records, packed equality", dict(counts))
    if old:
        print("PASS previous results preserved. New results", info["gains"]["by_status"])
    return answers


def named_row(row):
    return ("\t".join(row[k] for k in ("package", "module", "theorem", "status", "query", "exit"))+"\n").encode()


def check_named(path, gains, info):
    verify(path, info["sha256"]["named"])
    require(path.read_bytes() == b"".join(named_row(r) for r in gains.values()), "named order and status")
    print("PASS", len(gains), "individual checks and separate return codes")


def queries(a, gains, info):
    exe, lib = a.checker.resolve(strict=True), a.lib.resolve(strict=True)
    env = dict(os.environ, LEAN_PATH=str(lib), PATH="")

    def check(row):
        path = lib/(row["module"].replace(".", "/")+".olean")
        require(path.resolve(strict=True).is_relative_to(lib), path)
        conditional = row["status"] == "conditional-propext"
        result = subprocess.run([exe, MODE if conditional else "--explain", path, row["query"], "--lean-path"],
                                cwd=a.out, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=3600)
        require((result.returncode, result.stdout, result.stderr) ==
                (int(row["exit"]), b"", NOTICE if conditional else b""), (path, row["query"]))
        return named_row(row)

    target = a.out/"Named.tsv"
    with target.open("xb") as f, ThreadPoolExecutor(a.jobs) as pool:
        for data in pool.map(check, gains.values()):
            f.write(data)
    check_named(target, gains, info)


def main(folder, manifest):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True, help="new directory")
    cli.add_argument("--checker", type=Path)
    cli.add_argument("--lib", type=Path)
    src = cli.add_mutually_exclusive_group(required=True)
    src.add_argument("--inventory", type=Path, help="Kernel-Replay/MODULES.tsv")
    src.add_argument("--reports", type=Path, nargs=3, metavar=("STRICT", "DIRECT", "PACKED"))
    cli.add_argument("--baseline", type=Path, nargs=2, metavar=("OLD_STRICT", "OLD_DIRECT"))
    ref = cli.add_mutually_exclusive_group()
    ref.add_argument("--compiler", type=Path, help="trusted Lean 4.39 executable to recompute dependencies")
    ref.add_argument("--reference", type=Path, nargs=6, help="AxiomEdges folders for the six import groups")
    named = cli.add_mutually_exclusive_group()
    named.add_argument("--named", action="store_true", help="check each additional record in a new process")
    named.add_argument("--named-report", type=Path, help="verify the recorded per-process results")
    cli.add_argument("--jobs", type=int, default=1)
    a = cli.parse_args()
    if (a.inventory or a.named) and not (a.checker and a.lib):
        cli.error("checker runs require --checker and --lib")
    if a.compiler and not a.lib:
        cli.error("--compiler requires --lib")
    if a.jobs < 1:
        cli.error("--jobs must be positive")
    info, gains = targets(folder, manifest)
    a.out.mkdir()
    if a.inventory:
        data = modules(a.inventory)
        require(sha256(data).hexdigest() == ROOTS, "wrong module set or order")
        run(a, data)
        paths = [a.out/k for k in ["Strict.tsv", "Direct.tsv", "Packed.tsv"]]
    else:
        paths = a.reports
    answers = survey(*paths, a.baseline, gains, info)
    folders = collect(a) if a.compiler else a.reference
    if folders:
        for directory, group in zip(folders, GROUPS, strict=True):
            key = "Lake" if group[0] == "Lake.All" else group[0]
            verify(directory/"Statements.tsv", info["official"]["files"][key])
        reference(a, folders, answers)
        verify(a.out/"Official.tsv", info["sha256"]["official"])
    if a.named:
        queries(a, gains, info)
    elif a.named_report:
        check_named(a.named_report, gains, info)
