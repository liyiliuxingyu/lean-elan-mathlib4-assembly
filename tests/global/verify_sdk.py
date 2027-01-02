#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check any combination of the three release archives without unpacking or executing them."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "init"))
from check_release import expect, hash_stream, read_members


def members(path, info, prefix, is_zip):
    expect(path.stat().st_size == info["bytes"], "wrong archive size")
    with path.open("rb") as source:
        expect(hash_stream(source) == info["sha256"], "wrong archive hash")
    seen = set()
    files = {}
    total = 0
    manifest = None
    for name, size, src in read_members(path, is_zip):
        expect(name.startswith(prefix), name)
        k = name[len(prefix):]
        expect(k.casefold() not in seen and "\\" not in k and ":" not in k
               and not {"", ".", ".."}.intersection(k.split("/")), name)
        seen.add(k.casefold())
        total += size
        expect(total <= info["unpacked"] and len(seen) <= info["files"], "member limits")
        if k == "SHA256SUMS.txt":
            expect(size <= 32*1024*1024, "manifest too large")
            manifest = src.read()
            expect(sha256(manifest).hexdigest() == info["manifest_sha256"], "wrong manifest")
        else:
            files[k] = hash_stream(src)
    expect(manifest and len(seen) == info["files"] and total == info["unpacked"], "incomplete archive")
    lines = manifest.decode("utf8").splitlines()
    expect(len(lines) == len(files), "manifest length")
    expect({k: h for h, k in (line.split("  ", 1) for line in lines)} == files, "member hashes")
    print("PASS", path.name, len(seen), "files", total, "bytes", flush=True)
    return files


def portable(files, prefix, meta):
    expected = json.loads((HERE / "kit/pins172.json").read_bytes())
    actual = {k[len(prefix):]: h for k, h in files.items() if k.startswith(prefix)}
    if prefix:
        expect(actual.pop("SHA256SUMS.txt") == meta["kit"]["manifest_sha256"], "embedded kit hash")
    expect(expected == actual, "portable inventory")
    expect(actual["Index.html"] == meta["kit"]["html_sha256"], "offline page")
    expect(actual["Fields/Results.json"] == meta["checks"]["fieldview"]["sha256"], "field report")


def sdk(files, fmt, meta):
    windows = fmt == "coff"
    root = "Lean-Builder/" if windows else ""
    checks = "Checks/" if windows else "checks/"
    images = meta["images"][fmt]
    expect(files[root + "lib/libLeanAsm.a"] == meta["archives"][fmt]["archive"], "static library")
    expect(files[checks + "Observed.tsv"] == meta["history"]["table_sha256"], "initializer flags")
    expect(files[checks + "Accesses.tsv"] == meta["checks"]["live"]["table_sha256"], "global history")
    expect(files[checks + "Fields.json"] == meta["checks"]["fieldview"]["sha256"], "field checks")
    for key in ("Shift", "Dispatch", "Live", "Rows", "All" if windows else "Mathlib"):
        label = "SDK-" + key if windows and key != "Dispatch" else key
        if not windows and key == "Rows":
            label = "Binomial"
        expect(files[checks + key + ".globals.tsv"] == images[label]["table"], key + " global table")
    if windows:
        cases = json.loads((HERE.parents[1] / "windows/global/checks.json").read_bytes())
        expect({k[len(checks):]: h for k, h in files.items() if k.startswith(checks)} == cases, "studio checks")
        expect(files["Checks/Dispatch.exe"] == images["Dispatch"]["executable"], "Dispatch")
        portable(files, "Global/LeanAsm-Global/", meta)
        expect(files[root + "lean-fieldview.exe"] == files["Global/LeanAsm-Global/Windows/lean-fieldview.exe"],
               "Windows field viewer")
    else:
        for key in ("Mathlib", "Binomial", "Shift", "Live", "Dispatch"):
            expect(files["bin/" + key] == images[key]["executable"], key)
        expect(files["bin/Observe"] == meta["history"]["elf"], "Observe")
        kit = json.loads((HERE / "kit/pins172.json").read_bytes())
        for prog in ("lean-c-global", "lean-fieldview"):
            expect(files["bin/" + prog] == kit["Linux/" + prog], prog)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("windows", "linux", "portable"):
        p.add_argument("--" + k, type=Path)
    arg = p.parse_args()
    if not any(vars(arg).values()):
        p.error("supply --windows ZIP, --linux TAR.GZ or --portable ZIP")
    meta = json.loads((HERE / "sdk_results.json").read_bytes())
    expect(meta["stage"] == 172, "wrong stage")
    if arg.portable:
        portable(members(arg.portable, meta["kit"], "LeanAsm-Global/", True), "", meta)
    if arg.windows:
        sdk(members(arg.windows, meta["windows_kit"], "LeanAsm/", True), "coff", meta)
    if arg.linux:
        sdk(members(arg.linux, meta["linux_kit"], "LeanAsm-Mathlib/", False), "elf", meta)
    print("PASS all requested archives and cross-checks")


if __name__ == "__main__":
    main()
