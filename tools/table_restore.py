#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Rebuild an extracted stage 150 or 151 package, using only its .s files and pinned tool."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from io import StringIO
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from table_corpus import COLUMNS, TARGETS, TOOLS, check, digest, filename, save, verified
from table_stream import decode, encode

INDEX = {
    "Windows": "d7e79f1b98703127d488ab01260cdcc90196a64bd3fc9fff5b4301e4aa5dc3de",
    "Linux": "4b3add26b372c08fdd4183bb56c0d5df7ee922339fef3f350f8ec3ac91145cbe",
}


def catalog(folder, pins=INDEX, columns=COLUMNS):
    raw = (folder/"Catalog.tsv").read_bytes()
    h = digest(raw)
    candidates = [t for t in pins if pins[t] == h]
    check(len(candidates) == 1, "unexpected Catalog.tsv")
    which, = candidates
    source = csv.DictReader(StringIO(raw.decode("utf-8")), delimiter="\t")
    rows = list(source)
    check(tuple(source.fieldnames) == columns, "columns")
    check(len(rows) == len({r["key"] for r in rows}) == TARGETS[which], "count")
    paths = set()
    for r in rows:
        k = filename(r["path"])
        check(r["target"] == which and k.endswith(".s") and k.lower() not in paths, k)
        paths.add(k.lower())
    return which, rows


def batches(rows):
    batch, size = [], 0
    for r in rows:
        length = int(r["text_bytes"])+4
        if batch and (len(batch) >= 768 or size + length > 64 << 20):
            yield batch
            batch, size = [], 0
        batch.append(r)
        size += length
    if batch:
        yield batch


def assemble(folder, dest, program, rows, resume):
    # Stream files in the scratch directory are never shared between batches.
    sources = []
    for r in rows:
        path = folder/r["path"]
        body = verified(path, r["text_sha256"])
        check(len(body) == int(r["text_bytes"]), path)
        sources.append(body)
    with TemporaryDirectory(dir=dest) as td:
        work = Path(td)
        source = work/"Text"
        raw = work/"Objects"
        again = work/"Copy"
        save(source, encode("text", sources))
        for action, left, right in [("build-all", source, raw), ("dump-all", raw, again)]:
            subprocess.run([program, action, left, right], cwd=work, check=True,
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, timeout=1200)
        objects = decode("objects", raw.read_bytes())
        check(again.read_bytes() == source.read_bytes(), rows[0]["key"]+" text")
    report, stats = [], Counter()
    for r, data in zip(rows, objects, strict=True):
        value = r["object_sha256"]
        key = r["path"][:-2]+".o"
        path = dest/key
        check(len(data) == int(r["object_bytes"]) and digest(data) == value, r["key"])
        check(not path.parent.is_symlink() and path.parent.resolve().parent == dest, path)
        if resume and path.exists():
            check(not path.is_symlink() and data == path.read_bytes(), path)
            stats["rechecked"] += 1
        else:
            save(path, data)
            check(path.read_bytes() == data, key)
        stats.update(objects=1, object_bytes=len(data), text_bytes=int(r["text_bytes"]))
        report.append(value+"  "+key+"\n")
    return report, stats


def restore(folder, dest, names, jobs, resume):
    folder = folder.resolve(strict=True)
    field_mode = digest((folder/"Catalog.tsv").read_bytes()) not in INDEX.values()
    if field_mode:
        from field_package import INDEX_FIELDS, FIELD_TOOLS, FIELDS
        target, items = catalog(folder, INDEX_FIELDS, FIELDS)
    else:
        target, items = catalog(folder)
    if names:
        wanted = set(names)
        items = [r for r in items if r["name"] in wanted or r["key"] in wanted]
        found = {s for r in items for s in (r["name"], r["key"])}
        check(wanted <= found, sorted(wanted-found))
    key = "Windows/lean-table.exe" if os.name == "nt" else "Linux/lean-table"
    if field_mode:
        key = key.replace("lean-table", "lean-fields")
    program = folder/"Tools"/key
    verified(program, (FIELD_TOOLS if field_mode else TOOLS)[key])
    check(dest.resolve() != folder and folder not in dest.resolve().parents, "use a separate folder")
    if resume:
        check(dest.is_dir() and not dest.is_symlink(), "missing output directory")
    else:
        dest.mkdir()
    dest = dest.resolve(strict=True)
    list_file = dest/"Objects.txt"
    plan = (target+"\n"+"".join(r["key"]+"\n" for r in items)).encode("utf-8")
    if resume:
        check(not list_file.is_symlink() and list_file.read_bytes() == plan, "different selection")
    else:
        save(list_file, plan)
    groups = list(batches(items))
    print(target, len(items), "objects in", len(groups), "batches", flush=True)
    report, total = [], Counter()

    def run(part):
        return assemble(folder, dest, program, part, resume)

    with ThreadPoolExecutor(jobs) as pool:
        queue = [pool.submit(run, part) for part in groups]
        try:
            for i, task in enumerate(queue, 1):
                records, stats = task.result()
                report.extend(records)
                total.update(stats)
                if i % 8 == 0 or i == len(groups):
                    print("Verified", total["objects"], "of", len(items), flush=True)
        except BaseException:
            for task in queue:
                task.cancel()
            raise
    check(total["objects"] == len(report) == len(items), "final count")
    sha = dest/"SHA256SUMS.txt"
    expected = "".join(report).encode("ascii")
    if resume and sha.exists():
        check(not sha.is_symlink() and sha.read_bytes() == expected, "existing inventory")
    else:
        save(sha, expected)
    print("PASS", target, dict(total), digest(expected))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("package", type=Path, help="directory containing Index.html and Tools")
    p.add_argument("output", type=Path, help="a fresh directory outside the package")
    p.add_argument("--only", action="append", help="exact module name or catalog key, repeatable")
    p.add_argument("--jobs", type=int, choices=range(1, 5), default=1)
    p.add_argument("--resume", action="store_true", help="recheck existing objects, never overwrite")
    a = p.parse_args()
    try:
        restore(a.package, a.output, a.only, a.jobs, a.resume)
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        p.exit(1, f"Cannot restore package. {e}\n")
