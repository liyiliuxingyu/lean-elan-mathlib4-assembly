#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Repeat the ten-module native replay test, including raw/archive parity.

The fixture list is only used by this test, never passed to the kernel.
The reader verifies each root with explicit import mappings. It does not
assume that all the other modules are visible to the current declaration.
"""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess

from dependencies import classify

HERE = Path(__file__).resolve().parent
MATH = {"Mathlib.Logic."+s for s in ("Basic", "Equiv.Defs", "Function.Basic",
                                     "Lemmas", "Nonempty", "Unique")}
INIT = ("Init", "Init.Prelude", "Init.Core", "Init.PropLemmas")


def require(cond, *info):
    if not cond:
        raise RuntimeError(info)


def verify(checker, reader, lib, corpus, jobs, work):
    archives = {}
    manifest = HERE.parents[1]/"mathlib4/catalog-full-corpus.tsv"
    for row in manifest.read_text(encoding="utf-8").splitlines():
        name, file, digest = row.split()
        if name in MATH:
            archive = corpus/file
            require(sha256(archive.read_bytes()).hexdigest() == digest, file)
            archives[name] = archive
    require(set(archives) == MATH, "missing archives")
    root = work/"restored"
    env = dict(os.environ, PATH="", HOME=str(work), ELAN_HOME=str(work/"no-elan"))
    env.pop("LEAN_PATH", None)
    subprocess.run([reader, "--restore", root, *archives.values()], check=True,
                   cwd=work, env=env, timeout=120)
    files = {}
    for name in [*sorted(MATH), *INIT]:
        folder = lib if name in INIT else root/".lake/build/lib/lean"
        files[name] = folder/(name.replace(".", "/")+".olean")
    # Enumerate declaration arrays independently of the application and
    # compare with the fixed release counts before checking any outcomes.
    tasks = []
    for name, path in files.items():
        if name == "Init":             # supplies edges to Init.* only
            continue
        for key, *_ in classify(path):
            tasks.append((name,".".join(map(str,key))))
    require(len(tasks) == len(set(tasks)) == 1612, len(tasks))
    require(sum(m in MATH for m, _ in tasks) == 817, "Mathlib count")
    expected = {tuple(line.split("\t")) for line in
                (HERE/"imported-passed.tsv").read_text(encoding="utf-8").splitlines()}
    require(expected <= set(tasks), expected-set(tasks))
    mappings = {m: [dep+"="+str(p) for dep, p in files.items() if dep != m] for m in files}

    def check(pair):
        name, thm = pair
        paths = [files[name]]
        if name in archives:
            paths.append(archives[name])
        verdict = None
        for path in paths:
            p = subprocess.run([checker, path, thm, *mappings[name]], env=env, cwd=work,
                               input=b"", capture_output=True, timeout=120)
            require(p.returncode in (0,1) and not p.stdout, pair, path, p.returncode, p.stderr)
            if p.returncode:
                require(p.stderr == b"lean-cache-check: unsupported or malformed term\n",
                        pair, path, p.stderr)
            else:
                require(not p.stderr, pair, p.stderr)
            require(verdict is None or verdict == p.returncode, "archive mismatch", pair)
            verdict = p.returncode
        return verdict

    passed = set()
    with ThreadPoolExecutor(jobs) as pool:
        for i, (key, rc) in enumerate(zip(tasks, pool.map(check, tasks)), 1):
            if not rc:
                passed.add(key)
            if i % 200 == 0:
                print(i, "of", len(tasks), "checked", flush=True)
    require(passed == expected, "lost", sorted(expected-passed), "new", sorted(passed-expected))
    counts, totals = Counter(k for k,_ in passed), Counter(k for k,_ in tasks)
    for m in sorted(totals):
        print(f"{m}: {counts[m]}/{totals[m]}")
    math = sum(counts[m] for m in MATH)
    print(f"Explicit imports: {math}/817 Mathlib raw and archive pairs, "
          f"{len(passed)-math}/795 Init declarations, {len(passed)}/1612 total")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("checker", type=Path)
    parser.add_argument("reader", type=Path, help="mathlib-ltar")
    parser.add_argument("lib", type=Path, help="official Lean 4.19.0 lib/lean")
    parser.add_argument("corpus", type=Path, help="pinned LTAR directory")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--scratch", type=Path)
    a = parser.parse_args()
    with TemporaryDirectory(dir=a.scratch) as tmp:
        verify(a.checker.resolve(), a.reader.resolve(), a.lib.resolve(), a.corpus.resolve(),
               a.jobs, Path(tmp).resolve())
