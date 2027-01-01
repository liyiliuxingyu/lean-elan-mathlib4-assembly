#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently verify the two stage 166 packages. No extraction or execution."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import tarfile
import zipfile


def expect(cond, description):
    if not cond:
        raise ValueError(description)


def hash_stream(f):
    h = sha256()
    for block in iter(lambda: f.read(131072), b""):
        h.update(block)
    return h.hexdigest()


def read_members(path, windows):
    if windows:
        with zipfile.ZipFile(path) as z:
            for item in z.infolist():
                expect(not item.is_dir() and (item.external_attr >> 28) == 8, item.filename)
                with z.open(item) as f:
                    yield item.filename, item.file_size, f
    else:
        with tarfile.open(path, "r|gz", bufsize=131072) as tar:
            for item in tar:
                expect(item.isfile(), item.name)
                with tar.extractfile(item) as f:
                    yield item.name, item.size, f


def check(path, info, windows):
    expect(path.stat().st_size == info["bytes"], "archive length")
    with path.open("rb") as stream:
        expect(hash_stream(stream) == info["sha256"], "archive hash")
    prefix = "LeanAsm/" if windows else "LeanAsm-Mathlib/"
    results = {}
    size = 0
    text = None
    for name, length, stream in read_members(path, windows):
        expect(name.startswith(prefix), "wrong top directory")
        k = name[len(prefix):]
        expect(k and k not in results and not set(k.split("/")) & {"", ".", ".."}
               and "\\" not in k and ":" not in k, name)
        if k == "SHA256SUMS.txt":
            expect(length < 32*1024**2, "manifest too large")
            text = stream.read()
            expect(sha256(text).hexdigest() == info["manifest_sha256"], "manifest")
        else:
            results[k] = hash_stream(stream)
        size += length
    expect(text and size == info["unpacked"] and len(results)+1 == info["files"], "inventory")
    lines = text.decode("utf8").splitlines()
    expect(len(lines) == len(results), "manifest count")
    refs = {k: h for h,k in (line.split("  ", 1) for line in lines)}
    expect(refs == results, "per-member comparison")
    print("PASS", path.name, len(lines)+1, "files", size, "bytes", flush=True)
    return results


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--windows", type=Path)
    cli.add_argument("--linux", type=Path)
    args = cli.parse_args()
    if not args.windows and not args.linux:
        cli.error("supply at least one archive")
    meta = json.loads(Path(__file__).with_name("linked.json").read_bytes())
    expect(meta["stage"] == 166, "stage")
    pairs = [(args.windows, True, "kit", "coff", "Lean-Builder/lib/libLeanAsm.a",
              "Lean-Builder/examples/BinomialRows.lean", "Checks/Observed.tsv"),
             (args.linux, False, "linux_kit", "elf", "lib/libLeanAsm.a",
              "rows/Program.lean", "checks/Observed.tsv")]
    for path, windows, kit, fmt, lib, example, trace in pairs:
        if path:
            files = check(path, meta[kit], windows)
            expect(files[lib] == meta["archives"][fmt]["archive"], "static archive")
            expect(files[example] == meta["example"]["lean"], "Lean source")
            expect(files[trace] == meta["history"]["table_sha256"], "observation history")
    print("PASS common source, platform libraries and guard history")


if __name__ == "__main__":
    main()
