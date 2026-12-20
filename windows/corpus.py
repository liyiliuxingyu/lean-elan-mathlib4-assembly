#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check local, hash-pinned archives from the 4.19.0 Mathlib corpus on Windows."""
import argparse
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

from check import ROOT, check, run


def expected():
    path = ROOT / "mathlib4"
    hashes = {name: digest for digest, name in
              (line.split() for line in (path / "ltar-corpus.sha256").read_text().splitlines())}
    for row in (path / "catalog-full-corpus.tsv").read_text().splitlines():
        module, name, digest = row.split()
        if module in {"Mathlib.Logic." + s for s in (
                "Basic", "Equiv.Defs", "Function.Basic", "Lemmas", "Nonempty", "Unique")}:
            hashes[name] = digest
    check(len(hashes) == 19)
    return hashes


def verify(out, corpus):
    files = []
    for name, digest in expected().items():
        p = corpus / name
        check(hashlib.sha256(p.read_bytes()).hexdigest() == digest, name)
        files.append(p)
    print(f"Verified {len(files)} SHA-256 digests", flush=True)
    bin = out / "bin"
    ltar, cat, olean = (bin / ("mathlib-" + n + ".exe") for n in ("ltar", "catalog", "olean"))
    with TemporaryDirectory(dir=out, prefix="缓存 ") as tmp:
        work = Path(tmp)
        idx = work / "catalog.dat"
        run(cat, "build", idx, *files)
        stats = run(cat, "stats", idx).stdout
        check(stats == b"archives\t19\ndeclarations\t3544\nunqueryable\t0\n", stats)
        tree = work / "restore"
        run(ltar, "--restore", tree, *files)
        run(ltar, "--restore", tree, *files, status=2)
        members = [p for p in tree.rglob("*") if p.is_file()]
        check(len(members) == 133 and len(list(tree.rglob("*.olean"))) == 19)
        for archive in files:
            rows = run(ltar, "--list", archive).stdout.decode().splitlines()
            for row in rows:
                member = row.split("\t")[-1]
                data = run(ltar, "--cat", archive, member).stdout
                check(data == (tree / member).read_bytes(), archive, member)
        for name, rel in [("Set.ext", "Data/Set/Defs"),
                          ("Nonempty.map", "Logic/Nonempty"),
                          ("Function.surjective_iff_hasRightInverse", "Logic/Function/Basic")]:
            hit = run(cat, "lookup", idx, name).stdout.decode().strip().split("\t")
            check(hit[:2] == ["theorem", name], hit)
            p = Path(hit[2])
            check(p in files)
            obj = tree / ".lake/build/lib/lean/Mathlib" / (rel + ".olean")
            term = run(olean, "--term", obj, name).stdout
            check(term.startswith(b"type\t") and b"\nproof\t" in term)
            check(term == run(ltar, "--term", p, name).stdout == run(cat, "term", idx, name).stdout)
        run(cat, "lookup", idx, "NoSuchDeclaration", status=1)
        print("Catalog: 3544 declarations, 133 restored files matched, 3 theorem dumps identical via all readers")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "build/windows")
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    verify(args.out.resolve(), args.folder.resolve())
