#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check a relocated Windows kit and every installed offline suite."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "windows"))
from combined import (validate_name, components, native_inventories, ELAN, LIST,
                      REBUILD, LEAN_REBUILD)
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
    with_elan = (folder / ELAN).is_dir()
    with_rebuild = (folder / REBUILD).is_dir()
    with_lean = (folder / LEAN_REBUILD).is_dir()
    native_elan = (folder / REBUILD / "ElanRebuild.exe").is_file()
    before_elan = set((folder / REBUILD).glob("Run-*")) if native_elan else set()
    previous = set((folder / LEAN_REBUILD).glob("Run-*")) if with_lean else set()
    suites = 4 + int(with_elan) + int(with_rebuild) + int(with_lean)
    count = {4: b"four", 5: b"five", 6: b"six", 7: b"seven"}[suites]
    print("Running", suites, "suites in the extracted directory", flush=True)
    with (out / "Test-All.txt").open("xb") as log:
        # Use the user's normal scheduling class. Lowering the entire process
        # tree here can starve short-lived children of the timed WinCheck test.
        result = subprocess.run([env["COMSPEC"], "/d", "/c", "Test-All.cmd", "--batch"],
                                cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=log,
                                stderr=subprocess.STDOUT, timeout=5400,
                                creationflags=subprocess.CREATE_NO_WINDOW)
    data = (out / "Test-All.txt").read_bytes()
    for expected in (b"WinCheck exit code 0", b"PASS - Lean, Mathlib, Lake and proof replay",
                     b"PASS - handwritten proof check", b"PASS - valid and invalid proofs tested",
                     b"PASS - all " + count + b" Windows suites"):
        require(expected in data, f"missing test result {expected!r}, see Test-All.txt")
    if (folder / "Lean-4.39/reports/SOLVER.json").is_file():
        require(b"PASS - incremental SAT solver" in data and b"PASS - native incremental SAT solver" in data,
                "missing solver tests")
    if (folder / "LeanAsm-Windows-x64/Build-UInt64.cmd").is_file():
        require(b"PASS - standalone UInt64 compiler and linker" in data, "missing native program test")
        wrapper = folder / "LeanAsm-Windows-x64/Win7-Test.cmd"
        if b"LeanAsm.exe" in wrapper.read_bytes():
            require(b"PASS - desktop assembly edit and link" in data, "missing desktop test")
    if (folder / "Lean-Builder/Recover-Object.cmd").is_file():
        require(b"PASS - recovered symbolic assembly" in data, "missing object recovery test")
    if (folder / "Lean-Builder/lean-assemble.exe").is_file():
        require(b"PASS - COFF through handwritten assembly to the same EXE" in data,
                "missing native COFF round trip")
    if (folder / "Lean-Builder/LeanAsmStudio.exe").is_file():
        require(b"PASS - generated C and restored assembly to the same EXE" in data and
                b"PASS - Windows studio built Identity and previewed C, assembly and disassembly" in data,
                "missing studio or native linker test")
    if with_elan:
        require(b"PASS - Elan local toolchain, Lean and Lake proxies" in data, "missing Elan result")
        require(not (tmp / "unused").exists(), "the inherited ELAN_HOME was used")
    if with_rebuild:
        if native_elan:
            from elan_rebuild import verify_run
            runs = set((folder / REBUILD).glob("Run-*")) - before_elan
            require(len(runs) == 1 and b"Elan 4.2.4 matches the reference." in data,
                    "missing Elan rebuild result")
            run = runs.pop()
            verify_run(run)
            version = subprocess.run([run / "elan.exe", "--version"], cwd=tmp, timeout=60,
                                     env=dict(env, ELAN_HOME=str(tmp / "version-home")),
                                     stdin=subprocess.DEVNULL, capture_output=True,
                                     creationflags=subprocess.CREATE_NO_WINDOW, check=True)
            require(version.stdout.strip() == b"elan 4.2.4", "wrong rebuilt Elan version")
        else:
            require(b"MATCH: 785 sources, 169 libraries, eight objects and ld.rsp verified." in data
                    and b"PASS - Elan-" in data and b"elan 4.2.4" in data, "missing Elan build")
        require(not (tmp / "unused").exists(), "the inherited ELAN_HOME was used")
    require(result.returncode == 0, "combined test failure")
    if with_lean:
        from lean_rebuild_check import check_run
        new = set((folder / LEAN_REBUILD).glob("Run-*")) - previous
        require(len(new) == 1 and b"All requested programs match." in data,
                "missing Lean rebuild result")
        check_run(new.pop())
    print("Passed all suites. Rechecking installed files.", flush=True)
    require(hash_path(manifest) == before, "manifest changed")
    found = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        validate_name(name)
        f = (folder / name).resolve(strict=True)
        require(name not in found and f.is_relative_to(folder) and hash_path(f) == digest,
                "file missing or changed: " + name)
        found[name] = digest
        if len(found) % 10000 == 0:
            print("Verified", len(found), "installed files", flush=True)
    native_inventories(found)
    require(components(found) <= found.keys() and with_elan == (ELAN + "ELAN.json" in found) and
            with_rebuild == (REBUILD + "Build-Elan.cmd" in found) and
            with_lean == (LEAN_REBUILD + "Build-Lean.cmd" in found), "missing component")
    record(out / "TESTS.json", dict(suites=suites, exit=result.returncode,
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
