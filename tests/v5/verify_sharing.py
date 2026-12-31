#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify two policies, a packed replay, changes since stage 138 and optional Lean references."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess

from propext import MODE, NOTICE
from propext_package import STRICT, CONDITIONAL, TAGS, require
from verify_propext import ROOTS, collect, modules, reference, run

CURRENT = ("6fb99aca16b229a75a64fc73da3058416171e0c6851c76715047c511cee730fc",
           "7607c56e0c7d7c960561936604125b0cda342158ee436f5a35a6d0b0e51539f7")
ADDED = "b78632b5f74a840e5264807aaa20cd7c3f21bd3c84e1c602e8772bfb4b5b7e39"
NAMED = "bb6a100b6bff4cf36a718e6ac2fde22d168edd3c200868b2c0ca91f0b0483565"
OFFICIAL = "24a7b6a7a793d312e378077ae67f5d232e657bc3d1e85fccfb4690849ae41e62"


def verify(path, expected):
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    require(h.hexdigest() == expected, (path, h.hexdigest()))


def targets():
    path = Path(__file__).parent/"sharing/Gains.tsv"
    verify(path, ADDED)
    gains = {}
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            key = row["module"], row["theorem"]
            require(key not in gains and row["status"] in TAGS[::3], key)
            query = re.sub(r"(^|\.)#([0-9]+)(?=\.|$)", r"\1\2", key[1])
            require(query == row["query"] and row["exit"] == ("0" if row["status"] == "checked" else "4"), key)
            gains[key] = row
    require(len(gains) == 282 and len({k[0] for k in gains}) == 110, "gain coverage")
    return gains


def records(path, strict):
    allowed = TAGS[:3] if strict else TAGS
    n, unit = 0, None
    with path.open(encoding="utf-8", newline="", buffering=1 << 20) as f:
        for line in f:
            require(line.endswith("\n") and "\r" not in line, "line ending")
            row = line[:-1].split("\t")
            status = row[0]
            if status == "unit":
                require(not unit and len(row) == 3 and row[1] == str(n) and row[2].endswith(".olean"), row)
                unit = row[2][:-6].replace("/", ".")
                n += 1
                local = Counter()
            elif status == "module":
                require(unit and list(map(int, row[1:])) ==
                        [sum(local.values()), *[local[k] for k in allowed]], row)
                unit = None
            else:
                require(unit and status in allowed and status != "rejected", row)
                require(len(row) == (2 if status in TAGS[::3] else 5), row)
                local[status] += 1
                yield (unit, row[1]), status, row[2:]
    require(not unit and n == 12120, (unit, n))


def policies(strict, direct, pins):
    for path, pin in zip((strict, direct), pins, strict=True):
        verify(path, pin)
    for a, b in zip(records(strict, True), records(direct, False), strict=True):
        key, status, details = b
        require(key == a[0] and (a[1] == "checked") == (status == "checked"), key)
        if status == "conditional-propext":
            require(a[1] == "unsupported" and a[2][0] in ("proof", "type")
                    and a[2][1:] == ["axiom", "propext"], key)
        yield key, status, details


def survey(strict, direct, packed, old, gains):
    verify(packed, CURRENT[1])
    require(packed.read_bytes() == direct.read_bytes(), "packed/mapped difference")
    counts, answers, found = Counter(), {}, set()
    current = policies(strict, direct, CURRENT)
    if old:
        previous = policies(*old, (STRICT, CONDITIONAL))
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
        if status != "unsupported":
            encoded = tuple(x.encode() for x in key)
            require(encoded not in answers, key)
            answers[encoded] = status.encode()
    require(found == gains.keys() and len(answers) == 27950, "missing theorem")
    require(counts == {"checked": 15163, "conditional-propext": 12787, "unsupported": 557854}, counts)
    print("PASS 12120 modules, 585804 records, packed equality", dict(counts))
    if old:
        print("PASS prior successes preserved, +86 strict, +196 explicitly conditional")
    return answers


def queries(a, gains):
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
        return ("\t".join(row[k] for k in ("package", "module", "theorem", "status", "query", "exit"))+"\n").encode()

    target = a.out/"Named.tsv"
    with target.open("xb") as f, ThreadPoolExecutor(a.jobs) as pool:
        for data in pool.map(check, gains.values()):
            f.write(data)
    verify(target, NAMED)
    print("PASS 282 fresh processes and separate return codes")


def main():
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
    cli.add_argument("--named", action="store_true", help="check the additional 282 records individually")
    cli.add_argument("--jobs", type=int, default=1)
    a = cli.parse_args()
    if (a.inventory or a.named) and not (a.checker and a.lib):
        cli.error("checker runs require --checker and --lib")
    if a.compiler and not a.lib:
        cli.error("--compiler requires --lib")
    if a.jobs < 1:
        cli.error("--jobs must be positive")
    gains = targets()
    a.out.mkdir()
    if a.inventory:
        data = modules(a.inventory)
        require(sha256(data).hexdigest() == ROOTS, "wrong module set or order")
        run(a, data)
        paths = [a.out/k for k in ["Strict.tsv", "Direct.tsv", "Packed.tsv"]]
    else:
        paths = a.reports
    answers = survey(*paths, a.baseline, gains)
    folders = collect(a) if a.compiler else a.reference
    if folders:
        reference(a, folders, answers)
        verify(a.out/"Official.tsv", OFFICIAL)
    if a.named:
        queries(a, gains)


if __name__ == "__main__":
    main()
