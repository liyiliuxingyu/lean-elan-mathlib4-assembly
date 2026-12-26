#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Tie the rebuilt offline release to the tested module snapshot and Linux ELF files."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "linux"))
from package_full import (PROGRAMS, TARGET, canonical, check_archive, digest, hash_path, require)


def read(file):
    return json.loads(file.read_bytes())


def audit(archive, folder, log):
    previous = read(HERE / "LINUX-RESULTS.json")
    native = read(HERE / "REBUILD-LINUX.json")["native"]
    restored = read(HERE / "OBJECT-RESULTS.json")["results"]["Linux"]
    offline = read(HERE / "REBUILD-RESULTS.json")["offline"]
    manifest = read(folder / "OFFLINE.json")
    require(manifest["module_source"] == offline["manifest"], "module source differs")
    require(restored["libLeanAsm"] == dict(sha256=native["archive_sha256"], members=native["members"])
            and previous["libLeanAsm"] == native["archive_sha256"], "native library differs")
    files = manifest["files"]
    binary = {}
    for name in PROGRAMS.values():
        path = folder / "bin" / name
        info = folder / "reports" / (name + ".json")
        record = read(info)
        h = hash_path(path)
        require(files["reports/" + info.name] == hash_path(info) and record["target"] == TARGET
                and record["executable"] == name and record["archive_sha256"] == previous["libLeanAsm"]
                and record["files"][name] == files["bin/" + name] == restored["identical_programs"][name] == h,
                "program or link receipt differs: " + name)
        binary[name] = dict(sha256=h, linked=record["linked"], required=record["required"],
                            needed=record["imports"])
    require(binary == previous["programs"], "link results differ from baseline")
    require(files["examples/Everything.c"] == previous["tests"]["generated_c"], "C reference differs")
    lines = log.read_text(encoding="utf-8").splitlines()
    checks = [line for line in lines if line.startswith("PASS: ")]
    require(checks == previous["tests"]["checks"] and "LINUX-LEAN-PASS" in lines and
            "ASSEMBLY-TEST-RC=0" in lines and not any(s.startswith("FAIL") for s in lines),
            "incomplete or failed guest tests")
    verified, checksum = check_archive(archive)
    require(verified == manifest and digest(canonical(manifest)) == hash_path(folder / "OFFLINE.json"),
            "archive and guest input manifest differ")
    return dict(schema=1, target=TARGET, modules=manifest["modules"], module_source=manifest["module_source"],
                libLeanAsm=restored["libLeanAsm"], programs=binary,
                tests=dict(checks=checks, console_sha256=hash_path(log), exit=0),
                archive=dict(sha256=checksum, manifest=hash_path(folder / "OFFLINE.json"),
                             files=len(files)+2, bytes=archive.stat().st_size))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("archive", "folder", "log", "out"):
        p.add_argument("--" + key, type=Path, required=True)
    args = p.parse_args()
    report = audit(args.archive, args.folder, args.log)
    with args.out.open("xb") as f:
        f.write(canonical(report))
    print("Verified", len(report["programs"]), "Linux programs")
