#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the Windows port of tests/core-check/mathlib.sh on six pinned modules."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import os
from pathlib import Path
import re
import sys
import tempfile

from check import check, run, ROOT


def verify(out, corpus, tc, work, jobs):
    lean, checker = tc / "bin/lean.exe", out / "bin/lean-cache-check.exe"
    modules = {}
    for row in (ROOT/"mathlib4/catalog-full-corpus.tsv").read_text().splitlines():
        name, file, digest = row.split()
        if re.fullmatch(r"Mathlib\.Logic\.(Basic|Equiv\.Defs|Function\.Basic|Lemmas|Nonempty|Unique)", name):
            archive = corpus / file
            check(sha256(archive.read_bytes()).hexdigest() == digest, name)
            modules[name] = archive
    check(len(modules) == 6)
    folder = work / "modules"
    run(out/"bin/mathlib-ltar.exe", "--restore", folder, *modules.values())
    env = dict(os.environ, TEMP=str(work), TMP=str(work), LEAN_SYSROOT=str(tc), LEAN_PATH=str(tc/"lib/lean"))
    check(run(lean, "--githash", env=env, cwd=work).stdout.strip() == b"6caaee842e9495688c1567e78c0e68dbb96942aa")
    root = folder/".lake/build/lib/lean"
    files = {name.replace(".", "/")+".olean": name for name in modules}
    rows = run(lean, "-j1", "--run", ROOT/"windows/Theorems.lean", *files, cwd=root, env=env)
    names = [line.split("\t") for line in rows.stdout.decode().splitlines()]
    check(len(names) == 817, len(names))
    run(sys.executable, "-B", ROOT/"tests/core-check/dependencies.py", "mathlib", folder)
    print("Official Lean enumerated 817 theorems across 6 modules. Dependency counts match.", flush=True)
    passed = {("Mathlib.Logic.Basic", name) for name in
              ("BAll.imp_left", "BAll.imp_right", "Fact.elim", "Fact.out")}

    def compare(item):
        path, name = item
        key = (files[path], name)
        status = 0 if key in passed else 1
        a = run(checker, root/path, name, status=status)
        b = run(checker, modules[key[0]], name, status=status)
        message = b"lean-cache-check: unsupported or malformed term\n" if status else b""
        check(not a.stdout and not b.stdout and a.stderr == b.stderr == message, item)
        return None if status else key

    accepted = set()
    with ThreadPoolExecutor(jobs) as pool:
        for index, got in enumerate(pool.map(compare, names), start=1):
            if got:
                accepted.add(got)
            if index % 100 == 0:
                print(f"{index} / {len(names)} matched both raw and compressed cases", flush=True)
    check(accepted == passed, sorted(accepted))
    print("817 paired verdicts: 4 checked proofs, 813 unsupported. Both paths agree.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "build/windows")
    parser.add_argument("--lean419", required=True, type=Path)
    parser.add_argument("--jobs", default=4, type=int)
    parser.add_argument("corpus", type=Path)
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=options.out.resolve().parent, prefix="six-") as tmp:
        verify(options.out.resolve(), options.corpus.resolve(), options.lean419.resolve(), Path(tmp), options.jobs)
