#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check a relocated complete Windows kit and run its four suites offline."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "windows"))
from combined import validate_name, ESSENTIAL, LIST
from replay import sha as hash_path, require, record


def check(folder, out):
    folder, out = folder.resolve(strict=True), out.resolve()
    require(not out.is_relative_to(folder) and not out.exists(), "use a new separate log directory")
    out.mkdir(parents=True)
    tmp = out / "temp"
    tmp.mkdir()
    manifest = folder / LIST
    before = hash_path(manifest)
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC",
                                      "PROCESSOR_ARCHITECTURE", "PROCESSOR_ARCHITEW6432") if k in os.environ}
    env.update(PATH="", LEAN_SYSROOT=str(tmp / "wrong"), LEAN_PATH=str(tmp / "wrong"),
               LEAN_SRC_PATH=str(tmp / "wrong"), ELAN_HOME=str(tmp / "unused"),
               TEMP=str(tmp), TMP=str(tmp), HOME=str(tmp), USERPROFILE=str(tmp))
    print("Running all four suites in the extracted directory", flush=True)
    with (out / "Test-All.txt").open("xb") as log:
        result = subprocess.run([env["COMSPEC"], "/d", "/c", "Test-All.cmd", "--batch"],
                                cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=log,
                                stderr=subprocess.STDOUT, timeout=5400,
                                creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW)
    data = (out / "Test-All.txt").read_bytes()
    for expected in (b"WinCheck exit code 0", b"PASS - Lean, Mathlib, Lake and proof replay",
                     b"PASS - handwritten proof check", b"PASS - valid and invalid proofs tested",
                     b"PASS - all four Windows suites"):
        require(expected in data, f"missing test result {expected!r}, see Test-All.txt")
    require(result.returncode == 0, "combined test failure")
    print("Passed all four suites. Rechecking installed files.", flush=True)
    require(hash_path(manifest) == before, "manifest changed")
    found = set()
    for line in manifest.read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        validate_name(name)
        f = (folder / name).resolve(strict=True)
        require(name not in found and f.is_relative_to(folder) and hash_path(f) == digest,
                "file missing or changed: " + name)
        found.add(name)
        if len(found) % 10000 == 0:
            print("Verified", len(found), "installed files", flush=True)
    require(ESSENTIAL <= found, "missing component")
    record(out / "TESTS.json", dict(suites=4, exit=result.returncode,
           verified_including_manifest=len(found)+1, list_sha256=before,
           log_sha256=hashlib.sha256(data).hexdigest(),
           space_in_path=" " in str(folder), unicode_path=not str(folder).isascii()))
    print("All suites and files accepted", len(found)+1, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--out", type=Path, required=True)
    opts = p.parse_args()
    check(opts.folder, opts.out)
