#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Rebuild the Stage 142 support units and emit verified relocation listings and plans."""
from argparse import ArgumentParser
from collections import Counter
from csv import DictReader
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

from repack_package import check, digest, filename, file_hash, hashes, ROOT

sys.path.insert(0, str(ROOT/"tests/reloc"))
from verify import verify

INVENTORIES = {
    "Windows": [
        "259d957100521afc6a1f7a0748c2669326e8799d581da1c000a461b1030916de",
        "91dedebfb7a249300fde8d20c9b83d958389b12414e3ae8b33e5e5967f9f1aa0"
    ],
    "Linux": [
        "6cbf7b971311827a8af969370d9d97f41fc137003e6fb28f6361bf1e646ddeea",
        "a1798cca9cf180822adf50eed04118811d09a04d68497bf1fe395a7b185dae62"
    ],
    "Elan": [
        "70a1c1d53af3e425327e8569dbcb2df997f1b0067880089f4225280025d2a027",
        "127d2d40250f3a7a13f1be316c29a7ab9753ec4a8029f75e9251a05ca800127a"
    ]
}
PLAN = "d0e99ca28c1a64d8f4cfd2877bf1d34d4236a6e8d14f75f61cdc3924c448e6a3"


def inventory(root):
    return {p.relative_to(root).as_posix(): file_hash(p) for p in root.rglob("*") if p.is_file()}


def elan_plan(data, links):
    rows = []
    seen = Counter()
    for line in data.decode("ascii").splitlines():
        row = line.split("\t")
        if row[0] in ("M", "O"):
            k = "Images/"+row[3][:-1]+"s"
            old, new, obj = links[k]
            check(row[2] == old and row[4] == obj, k)
            row[2] = new
            seen[k] += 1
        rows.append("\t".join(row)+"\n")
    plan = "".join(rows).encode("ascii")
    check(set(seen) == set(links) and sum(seen.values()) == 787 and digest(plan) == PLAN, "plan")
    return plan


def convert(args):
    root = args.original.resolve(strict=True)
    out = args.out.resolve()
    before, after = INVENTORIES[args.group]
    old_files = inventory(root)
    check(digest(hashes(old_files)) == before, "input inventory")
    check(not out.is_relative_to(root), "separate output required")
    assembler = args.assembler.resolve(strict=True)
    reloc = args.reloc.resolve(strict=True)
    out.mkdir()
    unit_file = "ALL-UNITS.tsv" if args.group == "Elan" else "UNITS.tsv"
    units = (root/unit_file).read_bytes()
    lines = ["path\tobject_sha256\tprior_sha256\tsource_sha256\tbytes\tcode\tother\n"]
    links = {}

    def write(k, data):
        dest = out/filename(k)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as f:
            f.write(data)

    with TemporaryDirectory(dir=out) as temp:
        def run(*argv):
            p = subprocess.run(argv, cwd=temp, timeout=180, capture_output=True, stdin=subprocess.DEVNULL)
            check(p.returncode == 0, (argv, p.returncode, p.stderr[-300:]))

        for i, row in enumerate(DictReader(StringIO(units.decode()), delimiter="\t")):
            k, pin = row["source"], row["object_sha256"]
            old = (root/filename(k)).read_bytes()
            check(k not in links and digest(old) == old_files[k], k)
            obj, src, again = [Path(temp)/(str(i)+ext) for ext in (".o", ".s", ".back")]
            run(assembler, root/k, obj)
            data = obj.read_bytes()
            check(digest(data) == pin, k)
            run(reloc, "dump", obj, src)
            text = src.read_bytes()
            stats = verify(data, text, old)
            run(reloc, "build", src, again)
            check(again.read_bytes() == data, k)
            links[k] = old_files[k], digest(text), pin
            fields = [k, pin, old_files[k], digest(text), len(text), stats["code"], stats["data"]]
            lines.append("\t".join(map(str, fields))+"\n")
            write(k, text)
            if (i+1) % 100 == 0:
                print("Rebuilt", i+1, flush=True)

    check(len(links) == {"Windows": 174, "Linux": 172, "Elan": 785}[args.group], "unit count")
    write("UNITS.tsv", units)
    write("RELOCATIONS.tsv", "".join(lines).encode("ascii"))
    for k in sorted(set(old_files) - set(links)):
        if args.group == "Elan":
            keep = k == "ld.rsp" or k.startswith("LICENSES/")
        else:
            keep = k == "TARGET.txt" or k.endswith("/MEMBERS.tsv") or k.startswith("Metadata/")
        write(k if keep else "Reference/"+k, (root/k).read_bytes())
    if args.group == "Elan":
        write("ELAN.tsv", elan_plan((root/"ELAN.tsv").read_bytes(), links))
    check(digest(hashes(inventory(out))) == after, "converted inventory")
    print("PASS", args.group, len(links), after)


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("group", choices=INVENTORIES)
    for field in ("original", "assembler", "reloc", "out"):
        ap.add_argument("--"+field, type=Path, required=True)
    convert(ap.parse_args())
