#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check pinned compressed Mathlib modules with the native reader and upstream kernel."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def check_module(module, archive, digest, reader, kernel, env, work):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != digest:
        raise ValueError(f"{module}: archive checksum mismatch")
    with tempfile.TemporaryDirectory(dir=work) as directory:
        raw = Path(directory, "module.olean")
        rows = Path(directory, "rows.tsv")
        member = "././././.lake/build/lib/lean/" + module.replace(".", "/") + ".olean"
        with raw.open("wb") as out:
            subprocess.run([reader, "--cat", archive, member], stdout=out, check=True)
        with rows.open("wb") as out:
            run = subprocess.run([reader, "--replay-all", archive], stdout=out)
        if run.returncode not in (0, 1):
            raise ValueError(f"{module}: native replay exited {run.returncode}")
        summary = subprocess.check_output([kernel, module, raw, rows], env=env, text=True)
        fields = summary.rstrip("\n").split("\t")
        if (len(fields) != 7 or fields[0] != module or
                any(not x.isdecimal() for x in fields[1:])):
            raise ValueError(f"{module}: malformed kernel summary")
        if run.returncode != int(int(fields[-1]) != 0):
            raise ValueError(f"{module}: native status disagrees with unverified count")
        return summary.rstrip("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True, help="official Lean 4.19.0 binary")
    parser.add_argument("--ltar", required=True, type=Path, help="built mathlib-ltar")
    parser.add_argument("--archives", required=True, type=Path)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("modules", nargs="+", help="module names from catalog-full-corpus.tsv")
    args = parser.parse_args()
    if args.jobs < 1 or len(set(args.modules)) != len(args.modules):
        parser.error("expected a positive job count and distinct module names")
    here = Path(__file__).resolve().parent
    manifest = {}
    for line in (here / "catalog-full-corpus.tsv").read_text().splitlines():
        module, filename, digest = line.split("\t")
        manifest[module] = args.archives / filename, digest
    for module in args.modules:
        if module not in manifest:
            parser.error(f"unknown module {module}")
    lean = shutil.which(args.lean)
    if not lean:
        parser.error(f"cannot locate Lean: {args.lean}")
    lean = Path(lean).resolve()
    if subprocess.check_output([lean, "--githash"], text=True).strip() != "6caaee842e9495688c1567e78c0e68dbb96942aa":
        parser.error("expected pinned Lean v4.19.0")
    prefix = Path(subprocess.check_output([lean, "--print-prefix"], text=True).strip())
    env = os.environ.copy()
    env["LEAN_SYSROOT"] = str(prefix)
    env["LD_LIBRARY_PATH"] = os.pathsep.join(filter(None, [
        str(prefix / "lib/lean"), env.get("LD_LIBRARY_PATH")]))
    with tempfile.TemporaryDirectory(prefix="mathlib-module-kernel-") as temp:
        work = Path(temp)
        kernel = work / "check"
        subprocess.run([lean, "-c", work / "check.c", here / "ReplayCacheModule.lean"], check=True)
        subprocess.run([prefix / "bin/leanc", "-leanshared", "-O2", "-o", kernel,
                        work / "check.c", "-lleanshared"], check=True)
        reader = args.ltar.resolve()

        def run(module):
            return check_module(module, *manifest[module], reader, kernel, env, work)

        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            for summary in pool.map(run, args.modules):
                print(summary, flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as ex:
        sys.exit(str(ex))
