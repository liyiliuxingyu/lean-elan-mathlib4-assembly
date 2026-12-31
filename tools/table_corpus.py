#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build separate Windows and Linux assembly trees from the verified streams."""
from argparse import ArgumentParser
from collections import Counter
import csv
from io import StringIO
from itertools import groupby
import json
from pathlib import Path
import re
import zipfile

from repack_package import ROOT, check, digest, file_hash, filename, hashes, verified
from table_stream import decode

TEST = ROOT/"tests/tables"
METADATA = "dfcddd220d7662814ecc21ba0c137dd2a44859a2300071dcea17191ad8280b47"
CATALOG = "9dbc01a34d89acfb3cb6375099da31e21769009802855bd936578b7699c1d6c2"
NOTICES = "51d1b4b00905b9f927358757f25aabe7d51512eb52656cc463988ffc740243aa"
TOOLS = {
    "Windows/lean-table.exe": "fdf3d5a742d882ed4985184ef0fc4dac5e0688984566ef2cd93f71333b2d2228",
    "Windows/VerifyAssembly.exe": "19217e4527ff67bbf9b86b725e095509a916d19fe5f80f49c1e41ec1d33eb969",
    "Linux/lean-table": "2e80338cac083ffb406dabc94b5414361468d52eae86edd9bacd3523487f0f1a"
}
TARGETS = {"Windows": 16709, "Linux": 12295}
COLUMNS = ("key", "target", "group", "name", "path", "object_bytes", "object_sha256",
           "text_bytes", "text_sha256", "primary", "auxiliary", "sections",
           "relocations", "strings", "hex_bytes")
EXAMPLES = {
    "Windows": ["Windows/00000", "Windows/07355", "Windows/08499", "WindowsSupport/0056",
                "ElanSupport/0295", "ElanSupport/0455", "Libraries/0178", "Libraries/2004"],
    "Linux": ["Linux/00000", "Linux/07355", "Linux/08499", "LinuxSupport/0000",
              "Startup/Scrt1", "Startup/crti", "Startup/crtn"]
}


def save(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(body)


def index(data, title, prefix=""):
    items = [[r[k] if k not in ("object_bytes", "text_bytes", "primary", "auxiliary", "sections",
              "relocations", "strings", "hex_bytes") else int(r[k]) for k in COLUMNS] for r in data]
    payload = json.dumps([title, prefix, items], ensure_ascii=True,
                         separators=(",", ":")).replace("<", r"\u003c")
    page = (TEST/"Catalog.html").read_text("utf-8")
    check(page.count("@@TABLE@@") == 1, "index template")
    return page.replace("@@TABLE@@", payload).encode()


def records(rows):
    return ("\t".join(COLUMNS)+"\n"+"".join(
        "\t".join(str(r[k]) for k in COLUMNS)+"\n" for r in rows)).encode("utf-8")


def derive(root, metadata, tables):
    """The checked text hash binds the complete printable assembly, including notes."""
    rows = list(csv.DictReader(StringIO(verified(metadata, METADATA).decode()), delimiter="\t"))
    check(len(rows) == 29004, "module count")
    by_key, totals = {}, Counter()
    for key, group in groupby(rows, lambda r: r["batch"]):
        check(re.fullmatch("[0-9]{4}", key), key)
        raw = decode("objects", (tables/key/"Objects.dat").read_bytes())
        texts = decode("text", (tables/key/"Texts.dat").read_bytes())
        for i, (data, text, item) in enumerate(zip(raw, texts, group, strict=True)):
            target = item["target"]
            path = filename(item["path"])
            name = item["key"]
            check(name not in by_key and target in TARGETS and int(item["record"]) == i, name)
            check(len(data) == int(item["object_bytes"]) and digest(data) == item["object_sha256"], name)
            check(len(text) == int(item["text_bytes"]) and digest(text) == item["text_sha256"], name)
            check(text.startswith(b".table64 COFF\n" if target == "Windows" else b".table64 ELF\n"),
                  target)
            check(text.count(b"\t.coffsym ")+text.count(b"\t.elfsym ") == int(item["primary"]), path)
            item["relocations"] = text.count(b"\t.reloc ")
            item["strings"] = text.count(b"\t.str ")
            item["hex_bytes"] = sum(len(m[1])//2 for m in re.finditer(rb"\t\.hex ([0-9a-f]+)\n", text))
            totals.update(objects=len(data), text=len(text), relocations=item["relocations"],
                          strings=item["strings"], hex_bytes=item["hex_bytes"])
            by_key[name] = item
            save(root/target/path, text)
        if int(key) % 24 == 0:
            print("Checked", len(by_key), "objects", flush=True)
    check(totals == dict(objects=2174071608, text=11841566225, relocations=32169839,
                         strings=4372603, hex_bytes=98303015), totals)
    save(root/"Catalog.tsv", records(sorted(rows, key=lambda r: r["key"])))
    check(file_hash(root/"Catalog.tsv") == CATALOG, "index digest")
    print("Verified", len(rows), "objects", dict(totals), file_hash(root/"Catalog.tsv"))


def make(root, tools, notices, standalone):
    body = verified(root/"Catalog.tsv", CATALOG)
    rows = list(csv.DictReader(StringIO(body.decode()), delimiter="\t"))
    check(len(rows) == len({r["key"] for r in rows}) == 29004, "duplicate key")
    for target, n in TARGETS.items():
        folder = root/target
        chosen = [r for r in rows if r["target"] == target]
        check(len(chosen) == n, target)
        table = {filename(r["path"]): r["text_sha256"] for r in chosen}
        check(len(table) == n == len({k.lower() for k in table}), target)

        def add(k, data):
            check(k not in table, k)
            save(folder/filename(k), data)
            table[k] = digest(data)

        add("LICENSE", (ROOT/"LICENSE").read_bytes())
        add("Notices.zip", verified(notices, NOTICES))
        add("Catalog.tsv", records(chosen))
        add("Index.html", index(chosen, target))
        for k, pin in sorted(TOOLS.items()):
            add("Tools/"+k, verified(tools/k, pin))
        for k in ("Win7-Test.cmd", "Rebuild.cmd", "Linux.sh", "README.txt"):
            data = (TEST/k).read_bytes().replace(b"\r\n", b"\n")
            add(k, data if k.endswith(".sh") else data.replace(b"\n", b"\r\n"))
        examples = [r for r in chosen if r["key"] in EXAMPLES[target]]
        check(len(examples) == len(EXAMPLES[target]), "sample count")
        add("Examples.txt", "".join(
            f"{r['path']} {r['object_sha256']} {r['text_sha256']} Case{i:02d}\n"
            for i, r in enumerate(examples)).encode())
        add("Target.txt", f"{target} {n} {len(examples)}\n".encode())
        add("SHA256SUMS.txt", hashes(table))
        print(target, len(table), table["SHA256SUMS.txt"])
    save(root/"Index.html", index(rows, "All", standalone))


def pack(folder, dest, family="Tables"):
    check(family in ("Tables", "Fields"), "package name")
    key = "LeanAsm-"+family+"-"+folder.name
    table = {}
    for row in (folder/"SHA256SUMS.txt").read_text("ascii").splitlines():
        h, k = row.split("  ", 1)
        check(k not in table, k)
        table[filename(k)] = h
    check(len([k for k in table if k.endswith(".s")]) == TARGETS[folder.name], folder)
    table["SHA256SUMS.txt"] = file_hash(folder/"SHA256SUMS.txt")
    with zipfile.ZipFile(dest, "x", allowZip64=True) as z:
        for k in sorted(table):
            info = zipfile.ZipInfo(key+"/"+k, (2026, 12, 31, 0, 0, 0))
            info.create_system = 3
            run = k.startswith("Tools/") or k.endswith(".sh")
            info.external_attr = (0o100755 if run else 0o100644) << 16
            data = verified(folder/k, table[k])
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=5)
    with zipfile.ZipFile(dest) as z:
        check(len(table) == len(z.namelist()), "inventory")
        for k, h in table.items():
            check(digest(z.read(key+"/"+k)) == h, k)
    print("PASS", key, len(table), dest.stat().st_size, file_hash(dest))


def main():
    ap = ArgumentParser(description=__doc__)
    cmd = ap.add_subparsers(dest="action", required=True)
    a = cmd.add_parser("derive", help="write .s files from validated batches")
    a.add_argument("--metadata", required=True, type=Path)
    a.add_argument("--batches", required=True, type=Path)
    b = cmd.add_parser("index", help="write tools, indexes and inventories")
    b.add_argument("--tools", required=True, type=Path)
    b.add_argument("--notices", required=True, type=Path)
    b.add_argument("--prefix", default="", help="relative path for the combined index")
    for p in (a, b):
        p.add_argument("--root", required=True, type=Path)
    c = cmd.add_parser("zip", help="verify and package one target")
    c.add_argument("folder", type=Path)
    c.add_argument("output", type=Path)
    args = ap.parse_args()
    if args.action == "derive":
        args.root.mkdir()
        derive(args.root, args.metadata, args.batches)
    elif args.action == "index":
        check(not args.prefix or re.fullmatch("[a-zA-Z0-9_-]+/", args.prefix), "prefix")
        make(args.root, args.tools, args.notices, args.prefix)
    else:
        pack(args.folder.resolve(strict=True), args.output)


if __name__ == "__main__":
    main()
