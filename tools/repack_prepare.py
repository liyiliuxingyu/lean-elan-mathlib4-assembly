#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Collect the reviewed objects by digest and recreate both sets of seed programs on Windows."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys

from repack_package import PROFILE, ROOT, check, digest, file_hash, verified

sys.path.insert(0, str(ROOT/"tests/reloc"))
from verify import verify


def prepare(args):
    tools = PROFILE["Tools"]
    # Select by object digest. Directory order and compiler filenames do not
    # have to match, e.g. link-pie.o in the Linux build is exported as pie.o.
    needed = {spec["object"] for table in tools.values() for spec in table["objects"].values()}
    inputs = {}
    for folder in args.objects:
        for path in folder.resolve(strict=True).glob("*.o"):
            if path.is_file():
                h = file_hash(path)
                if h in needed:
                    inputs[h] = path
    check(needed == set(inputs), "missing objects " + ", ".join(sorted(needed - set(inputs))))
    reloc, win, elf = (p.resolve(strict=True) for p in (args.reloc, args.link, args.link_elf))
    pe = tools["Windows"]["programs"]
    for p, app in ((reloc, "lean-reloc.exe"), (win, "lean-link.exe"), (elf, "lean-link-elf.exe")):
        check(file_hash(p) == pe[app]["sha256"], p)
    root = args.out.resolve()
    root.mkdir()

    def run(*argv):
        p = subprocess.run(argv, cwd=root, timeout=180, capture_output=True, stdin=subprocess.DEVNULL)
        check(p.returncode == 0, (argv, p.returncode, p.stderr[-300:]))

    def convert(tool, path, folder, name, row):
        data = verified(path, row["object"])
        obj, src = (folder/(name+ext) for ext in (".o", ".s"))
        run(tool, "dump", path, src)
        stats = verify(data, verified(src, row["source"]))
        run(tool, "build", src, obj)
        check(obj.read_bytes() == data, name)
        if "stats" in row:
            check(dict(stats) == row["stats"], name)
        else:
            check((stats["code"], stats["data"]) == (row["code"], row["other"]), name)

    for target in ("Windows", "Linux"):
        table = tools[target]
        folder = root/target
        folder.mkdir()
        for name, row in table["objects"].items():
            convert(reloc, inputs[row["object"]], folder, name, row)
        linker, entry = (win, "win_start") if target == "Windows" else (elf, "_start")
        for app, row in table["programs"].items():
            run(linker, "--expect", row["sha256"], entry, folder/app,
                *(folder/(unit+".o") for unit in row["units"]))
            check(file_hash(folder/app) == row["sha256"], app)
        print("PASS", target, len(table["objects"]), "objects", len(table["programs"]), "tools")

    folder = root/"Startup"
    folder.mkdir()
    for k, row in PROFILE["Startup"].items():
        convert(root/"Windows/lean-reloc-z.exe", (args.startup/(k+".o")).resolve(strict=True),
                folder, k, row)
    print("PASS three startup objects")


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    for field in ("out", "reloc", "link", "link-elf", "startup"):
        ap.add_argument("--"+field, type=Path, required=True)
    ap.add_argument("--objects", type=Path, nargs="+", required=True, help="directories with .o files")
    prepare(ap.parse_args())
