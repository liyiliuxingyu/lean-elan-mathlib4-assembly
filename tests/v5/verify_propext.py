#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Recheck the complete v5 inventory, with optional Lean axiom and fresh-process controls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess

from propext import MODE, NOTICE
from propext_package import STRICT, CONDITIONAL, require, survey

ROOTS = "1b8138b8533040e86c0d9963bf89486fe78fa210cac481ddee2b6dd0da40c88d"
GROUPS = (("Mathlib",), ("Lake.All", "LakeMain"), ("Leanc",),
          ("LeanChecker",), ("LeanExport",), ("LeanIR",))


def modules(file):
    with file.open(encoding="utf-8", newline="") as f:
        return b"".join(r["module"].encode()+b"\0" for r in csv.DictReader(f, delimiter="\t")
                        if r["view"] == "full")


def run(a, data):
    exe = a.checker.resolve(strict=True)
    ctx = dict(os.environ, LEAN_PATH=str(a.lib.resolve(strict=True)), PATH="")
    for flag, key in [("--explain", "Strict.tsv"), (MODE, "Direct.tsv")]:
        print("Checking", key, flush=True)
        with (a.out/key).open("xb") as out:
            p = subprocess.run([exe, flag, "--library", "--lean-path"], env=ctx,
                               input=data, stdout=out, stderr=subprocess.PIPE)
        require(p.returncode == 1 and not p.stderr, (key, p.returncode, p.stderr[:240]))
    print("Replaying the complete packed library", flush=True)
    with (a.out/"Packed.tsv").open("xb") as out, (a.out/"Pack.log").open("xb") as err:
        with subprocess.Popen([exe, "--pack-library", "--lean-path"], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=err, env=ctx) as pack:
            with subprocess.Popen([exe, MODE, "--packed-library"], stdin=pack.stdout,
                                  stdout=out, stderr=err, env=dict(ctx, LEAN_PATH="")) as check:
                pack.stdout.close()
                # The source program consumes every NUL-terminated module before emitting a byte.
                pack.stdin.write(data)
                pack.stdin.close()
                require(check.wait() == 1 and pack.wait() == 0, "packed transport")
    require(not (a.out/"Pack.log").stat().st_size, "packed diagnostics")


def split_records(report):
    targets = {}
    with report.open("rb") as f:
        for line in f:
            r = line[:-1].split(b"\t")
            if r[0] == b"unit":
                unit = r[2][:-6].replace(b"/", b".")
            elif r[0] in (b"checked", b"conditional-propext"):
                key = unit, r[1]
                require(key not in targets, key)
                targets[key] = r[0]
    return targets


def collect(a):
    compiler = a.compiler.resolve(strict=True)
    env = dict(os.environ, LEAN_PATH=str(a.lib.resolve(strict=True)), LEAN_NUM_THREADS="1",
               LEAN_SYSROOT=str(compiler.parent.parent))
    script = Path(__file__).with_name("AxiomEdges.lean").resolve(strict=True)
    directories = []
    for group in GROUPS:
        folder = a.out/group[0]
        folder.mkdir()
        subprocess.run([compiler, "-j1", "--run", script, *group], cwd=folder, env=env,
                       stdin=subprocess.DEVNULL, check=True)
        directories.append(folder)
    return directories


def reference(a, folders, records):
    answers = {}
    for folder in folders:
        with (folder/"Statements.tsv").open("rb", buffering=1<<20) as f:
            for line in f:
                module, _, name, _, deps = line[:-1].split(b"\t")
                key = module, name
                if key in records:
                    wanted = b"" if records[key] == b"checked" else b"propext"
                    require(deps == wanted, (module, name, deps, wanted))
                    answers[key] = deps
    require(records.keys() == answers.keys(), "missing per-module proof records")
    with (a.out/"Official.tsv").open("xb") as f:
        f.write(b"module\ttheorem\tassembly\tofficial_axioms\n")
        for key, kind in records.items():
            f.write(b"\t".join([*key, kind, answers[key]])+b"\n")
    print("Official dependencies match", len(answers), "records")


def queries(a, rows):
    exe = a.checker.resolve(strict=True)
    lib = a.lib.resolve(strict=True)
    env = dict(os.environ, LEAN_PATH=str(lib), PATH="")

    def one(row):
        mod, name, _ = row
        path = lib/(mod.replace(".", "/")+".olean")
        key = re.sub(r"(^|\.)#([0-9]+)(?=\.|$)", r"\1\2", name)
        require(path.resolve(strict=True).is_relative_to(lib), path)
        p = subprocess.run([exe, MODE, path, key, "--lean-path"], env=env, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=3600)
        require((p.returncode, p.stdout, p.stderr) == (4, b"", NOTICE), (mod, name, p.returncode))
        return mod+"\t"+name+"\t4\n"

    with (a.out/"Named.tsv").open("xb") as f, ThreadPoolExecutor(a.jobs) as pool:
        for i in range(0, len(rows), 80):
            for line in pool.map(one, rows[i:i+80]):
                f.write(line.encode())
            print("Named checks", min(len(rows), i+80), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new result directory")
    parser.add_argument("--checker", type=Path)
    parser.add_argument("--lib", type=Path)
    parser.add_argument("--inventory", type=Path, help="Kernel-Replay/MODULES.tsv")
    parser.add_argument("--reports", nargs=3, type=Path, metavar=("STRICT", "DIRECT", "PACKED"))
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--compiler", type=Path, help="trusted Lean 4.39 executable for the official collector")
    source.add_argument("--reference", type=Path, nargs=6, help="one directory per import group")
    parser.add_argument("--named", action="store_true", help="fresh process per conditional theorem")
    parser.add_argument("--jobs", type=int, default=1)
    a = parser.parse_args()
    if not a.reports and not a.inventory:
        parser.error("provide --inventory to run or --reports to audit")
    if (not a.reports or a.named) and not (a.checker and a.lib):
        parser.error("checker runs require --checker and --lib")
    if a.compiler and not a.lib:
        parser.error("--compiler requires --lib")
    if a.jobs < 1:
        parser.error("--jobs must be positive")
    a.out.mkdir()
    if a.reports:
        strict, direct, packed = a.reports
    else:
        data = modules(a.inventory)
        require(sha256(data).hexdigest() == ROOTS, "wrong module set or order")
        run(a, data)
        strict, direct, packed = (a.out/k for k in ["Strict.tsv", "Direct.tsv", "Packed.tsv"])
    info = survey(strict, direct)
    require(packed.read_bytes() == direct.read_bytes(), "ordered stream mismatch")
    records = split_records(direct)
    require(len(records) == 27668 and len(info["rows"]) == 12591, info["counts"])
    print("All records match", info["units"], "modules", info["counts"])
    print("Strict", STRICT, "optional", CONDITIONAL)
    folders = collect(a) if a.compiler else a.reference
    if folders:
        reference(a, folders, records)
    if a.named:
        queries(a, info["rows"])


if __name__ == "__main__":
    main()
