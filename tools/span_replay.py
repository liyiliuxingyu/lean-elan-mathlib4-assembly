#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Recover complete modules from both object layouts and reassemble their bytes."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path
import subprocess
import zipfile

from span_catalog import TARGETS, digest, require, read_export
from span_data import DEMO, MODULES, source_tables

ARCHIVES = {
    "Windows": "d5076bc694375808f3192308ee44a7dfac6ce840d5ea31aaeaf145492b9f515d",
    "Linux": "0771dbf363f6982f9b758f2fe338297fea5468af640f81cd4aa7216eb42c94d9",
}


def recover(tools, elf, src, folder, windows):
    target = folder/"Recovered.s"
    result = folder/"Rebuilt.o"
    if windows:
        args = ([tools/"lean-object.exe", src, target], [tools/"lean-assemble.exe", target, result])
    else:
        args = ([elf, "--recover", src, target], [elf, target, result])
    for command in args:
        subprocess.run(command, cwd=folder, check=True, stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, timeout=900)
    return target.read_bytes(), result.read_bytes()


def run(root, index, folder, tools, elf, jobs, demo):
    table = index/"Modules.tsv"
    require(digest(table.read_bytes()) == MODULES, "unexpected module list")
    with table.open(encoding="ascii", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    meta = source_tables(root)
    archives = {}
    for platform in TARGETS:
        archive = root/platform/f"LeanAsm-{platform}-x64-PortableRecovery.zip"
        require(digest(archive.read_bytes()) == ARCHIVES[platform], archive)
        archives[platform] = zipfile.ZipFile(archive)
    folder.mkdir()
    for platform in TARGETS:
        (folder/platform).mkdir()

    def one(entry):
        i, row, platform = entry
        mod, group = row["module"], row["group"]
        name = mod.replace(".", "/")
        src = root/platform/(group+"-index")
        data = read_export(src, meta[platform, group][mod], ".o")
        sub = folder/platform/f"{i:05d}"
        sub.mkdir()
        asm, obj = recover(tools, elf, src/(name+".o"), sub, platform == "Windows")
        require(obj == data, mod, platform, "reassembled object")
        old = archives[platform].read("src/"+name+".s")
        require(asm == old, mod, platform, "earlier recovered text")
        return (i, mod, platform, len(data), len(asm), digest(obj), digest(asm), 1)

    tasks = [(i, r, p) for i, r in enumerate(rows) if not demo or r["module"] in DEMO for p in TARGETS]
    with (folder/"Rows.tsv").open("x", encoding="ascii", newline="") as report, ThreadPoolExecutor(jobs) as pool:
        w = csv.writer(report, delimiter="\t", lineterminator="\n")
        w.writerow("number module target object_bytes assembly_bytes object_sha256 assembly_sha256 old_text_equal".split())
        for i, result in enumerate(pool.map(one, tasks), 1):
            w.writerow(result)
            if i % 500 == 0:
                print(f"Reassembled {i} / {len(tasks)}", flush=True)
    for archive in archives.values():
        archive.close()
    require(len(tasks) == (2*len(DEMO) if demo else 24240), "object count")
    print("PASS -", len(tasks), "full object reassemblies")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "index", "out", "tools", "elf"):
        p.add_argument("--"+arg, type=Path, required=True)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--demo", action="store_true")
    args = p.parse_args()
    require(1 <= args.jobs <= 16, "job count")
    run(*(k.resolve() for k in (args.root, args.index, args.out, args.tools, args.elf)),
        args.jobs, args.demo)
