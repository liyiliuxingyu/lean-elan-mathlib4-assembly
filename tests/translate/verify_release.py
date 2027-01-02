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
    expected = json.loads((HERE / "kit/pins.json").read_bytes())
    actual = {k[len(prefix):]: h for k, h in files.items() if k.startswith(prefix)}
    if prefix:
        expect(actual.pop("SHA256SUMS.txt") == meta["kit"]["manifest_sha256"], "embedded kit hash")
    expect(expected == actual, "portable inventory")
    expect(actual["Index.html"] == meta["kit"]["html_sha256"], "offline page")
    expect(actual["Source/examples/TranslatedSquare.lean"] == meta["example"]["lean"], "Lean input")
    for host, fmt, ext in (("Windows", "coff", ".exe"), ("Linux", "elf", "")):
        for kind in ("Object", "Listing"):
            expect(actual[host + "/" + kind + ext] == meta["images"][fmt][kind]["image"], kind)
        for ext in ("c", "o", "s"):
            k = "Program." + ext
            expect(actual["Full/" + host + "/" + k] == meta["example"][fmt][k], k)


def sdk(files, fmt, meta):
    windows = fmt == "coff"
    root = "Lean-Builder/" if windows else ""
    checks = "Checks/" if windows else "checks/"
    example = root + "examples/TranslatedSquare.lean" if windows else "shift/Program.lean"
    expect(files[root + "lib/libLeanAsm.a"] == meta["archives"][fmt]["archive"], "static library")
    expect(files[example] == meta["example"]["lean"], "Lean source")
    expect(files[checks + "Observed.tsv"] == meta["history"]["table_sha256"], "observed flags")
    for key in ("Shift", "Dispatch"):
        image = meta["images"][fmt][key]
        expect(files[checks + key + ".calls.tsv"] == image["table_sha256"], key + " call table")
    if windows:
        expect(files["Checks/Dispatch.exe"] == meta["images"][fmt]["Dispatch"]["image"], "Dispatch")
        portable(files, "Translate/LeanAsm-Translate/", meta)
    else:
        for key in ("Shift", "Dispatch", "Mathlib", "Binomial", "Observe"):
            expect(files["bin/" + key] == meta["images"][fmt][key]["image"], key)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("windows", "linux", "portable"):
        p.add_argument("--" + k, type=Path)
    arg = p.parse_args()
    if not any(vars(arg).values()):
        p.error("supply --windows ZIP, --linux TAR.GZ or --portable ZIP")
    meta = json.loads((HERE / "results.json").read_bytes())
    expect(meta["stage"] == 169, "wrong stage")
    if arg.portable:
        portable(members(arg.portable, meta["kit"], "LeanAsm-Translate/", True), "", meta)
    if arg.windows:
        sdk(members(arg.windows, meta["windows_kit"], "LeanAsm/", True), "coff", meta)
    if arg.linux:
        sdk(members(arg.linux, meta["linux_kit"], "LeanAsm-Mathlib/", False), "elf", meta)
    print("PASS all requested archives and cross-checks")


if __name__ == "__main__":
    main()
