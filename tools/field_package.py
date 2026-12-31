#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Package the two pinned .field64 exports and optionally preview their indexes."""
from argparse import ArgumentParser
import json
from pathlib import Path
import re

from field_export import FIELDS, PROGRAMS
from table_corpus import (EXAMPLES, NOTICES, ROOT, TARGETS, TOOLS, check, digest,
                          filename, hashes, pack, save, verified)
from table_restore import catalog

TEST = ROOT/"tests/payload"
INDEX_FIELDS = {
    "Windows": "1c1f114bcb3536203cd3befd2abce674a3b76a11fa62823afb32f46854d6dc73",
    "Linux": "65cc17c89531ec6d15e0abd8a7e89faba94982c26ce96e76a207a5a0b1dfa9be",
}
FIELD_TOOLS = {
    "Windows/lean-fields.exe": PROGRAMS["Windows"],
    "Windows/VerifyAssembly.exe": TOOLS["Windows/VerifyAssembly.exe"],
    "Linux/lean-fields": PROGRAMS["Linux"],
}
FRAME_PAGE = "33bc77f9b1c005d0b9553b215892834386030b67f6853d5398ed188151a71869"
STACK = {
    "Frames.tsv": "e8c63a1b471d38b0624b23192e499ac6734e76fb4dfe9267bc08247a0ae3fefb",
    "Summary.json": "393a87784ce9f108d6c575e8114f464e2d4a3ed3b00890859503b3c036d1089b",
}


def index(data, title, demos, prefix=""):
    strings = {"key", "target", "group", "name", "path", "object_sha256", "text_sha256"}
    items = [[r[k] if k in strings else int(r[k]) for k in FIELDS] for r in data]
    payload = json.dumps([title, prefix, items, demos], ensure_ascii=True,
                         separators=(",", ":")).replace("<", r"\u003c")
    page = (TEST/"Browser.html").read_text("utf-8")
    check(page.count("@@FIELDS@@") == 1, "index template")
    return page.replace("@@FIELDS@@", payload).encode()


def make(root, tools, notices, frames, stack, prefix, preview):
    dest = preview or root
    if preview:
        preview.mkdir()
    combined, demos = [], {}
    for target, n in TARGETS.items():
        which, chosen = catalog(root/target, INDEX_FIELDS, FIELDS)
        check(which == target, target)
        combined.extend(chosen)
        folder = dest/target
        table = {filename(r["path"]): r["text_sha256"] for r in chosen}
        example = "Modules/07355.s"
        demos[target] = verified(root/target/example, table[example]).decode("utf-8")

        def add(k, data):
            check(k not in table, k)
            save(folder/filename(k), data)
            table[k] = digest(data)

        if preview:
            add("Catalog.tsv", verified(root/target/"Catalog.tsv", INDEX_FIELDS[target]))
        else:
            table["Catalog.tsv"] = INDEX_FIELDS[target]
        add("LICENSE", (ROOT/"LICENSE").read_bytes())
        add("Notices.zip", verified(notices, NOTICES))
        add("Index.html", index(chosen, target, {target: demos[target]}))
        add("Frames.html", verified(frames, FRAME_PAGE))
        if target == "Windows":
            for k, pin in STACK.items():
                add(k, verified(stack/k, pin))
        for k, pin in sorted(FIELD_TOOLS.items()):
            add("Tools/"+k, verified(tools/k, pin))
        for k in ("Win7-Test.cmd", "Rebuild.cmd", "Linux.sh", "README.txt"):
            path = TEST/k if k == "README.txt" else ROOT/"tests/tables"/k
            data = path.read_bytes().replace(b"\r\n", b"\n")
            data = data.replace(b"lean-table", b"lean-fields").replace(b".table64", b".field64")
            data = data.replace(b"Tables-", b"Fields-")
            add(k, data if k.endswith(".sh") else data.replace(b"\n", b"\r\n"))
        examples = [r for r in chosen if r["key"] in EXAMPLES[target]]
        check(len(examples) == len(EXAMPLES[target]), "sample count")
        add("Examples.txt", "".join(
            f"{r['path']} {r['object_sha256']} {r['text_sha256']} Case{i:02d}\n"
            for i, r in enumerate(examples)).encode())
        add("Target.txt", f"{target} {n} {len(examples)}\n".encode())
        add("SHA256SUMS.txt", hashes(table))
        print(target, len(table), table["SHA256SUMS.txt"])
    check(len(combined) == len({r["key"] for r in combined}) == 29004, "keys")
    save(dest/"Index.html", index(sorted(combined, key=lambda r: r["key"]), "All", demos, prefix))


def main():
    ap = ArgumentParser(description=__doc__)
    cmd = ap.add_subparsers(dest="action", required=True)
    b = cmd.add_parser("index", help="write tools, indexes and inventories")
    for k in ("root", "tools", "notices", "frames", "stack"):
        b.add_argument("--"+k, required=True, type=Path)
    b.add_argument("--prefix", default="", help="relative path for the combined index")
    b.add_argument("--preview", type=Path, help="fresh folder for just the supplemental files")
    c = cmd.add_parser("zip", help="verify and package one target")
    c.add_argument("folder", type=Path)
    c.add_argument("output", type=Path)
    args = ap.parse_args()
    if args.action == "index":
        check(not args.prefix or re.fullmatch("[a-zA-Z0-9_-]+/", args.prefix), "prefix")
        make(args.root, args.tools, args.notices, args.frames, args.stack, args.prefix, args.preview)
    else:
        pack(args.folder.resolve(strict=True), args.output, "Fields")


if __name__ == "__main__":
    main()
