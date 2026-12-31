#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Re-export the stage 150 object trees with .field64 records for every payload."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from table_corpus import COLUMNS, check, digest, file_hash, save, verified
from table_restore import batches, catalog
from table_stream import encode, decode

PROGRAMS = {
    "Windows": "e7d965226973c2114a87bf8256f04849fc304da4df0f36156915520573afb63c",
    "Linux": "e59dd8cb87ac87dfde7b6048b537e964e7a2a1d577602d090fcd0f65b5d740d6",
}
FIELDS = COLUMNS[:-1]+("payload_bytes", "padding_bytes", "payloads", "functions",
                       "unwind", "codes", "address_indices", "group_members")
PADDING = re.compile(rb"(?m)^[0-9a-f]{8}\t\.pad ([0-9a-f]{8})\n")
SECTIONS = re.compile(rb"(?m)^[0-9a-f]{8}\t\.payload [0-9a-f]{8} ([0-9a-f]{8})\t# ")


def record(row, body):
    check(body.startswith(b".field64 ") and b"\t.hex " not in body, row["key"])
    padding = sum(int(x, 16) for x in PADDING.findall(body))
    sizes = SECTIONS.findall(body)
    payload = sum(int(x, 16) for x in sizes)
    check(payload+padding == int(row["hex_bytes"]), row["key"])
    values = dict(row, text_bytes=len(body), text_sha256=digest(body),
                  payload_bytes=payload, padding_bytes=padding, payloads=len(sizes),
                  functions=body.count(b"\t.pdata "), unwind=body.count(b"\t.unwind "),
                  codes=body.count(b"\t.uwop"), address_indices=body.count(b"\t.uleb128 "),
                  group_members=body.count(b"\t.member "))
    return "\t".join(str(values[k]) for k in FIELDS)+"\n"


def export(reference, objects, app, output, jobs):
    target, rows = catalog(reference)
    app = app.resolve(strict=True)
    check(file_hash(app) in PROGRAMS.values(), "expected a pinned lean-fields build")
    output.mkdir()
    output = output.resolve(strict=True)
    groups = list(batches(rows))

    def batch(items):
        inputs = [verified(objects/(r["path"][:-2]+".o"), r["object_sha256"]) for r in items]
        with TemporaryDirectory(dir=output) as td:
            work = Path(td)
            raw, text, copy = (work/k for k in ("Objects", "Sources", "Copy"))
            save(raw, encode("objects", inputs))
            for name, src, dest in [("dump-all", raw, text), ("build-all", text, copy)]:
                subprocess.run([app, name, src, dest], cwd=work, check=True, timeout=1200,
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            check(raw.read_bytes() == copy.read_bytes(), items[0]["key"])
            sources = decode("text", text.read_bytes())
        lines = []
        for r, body in zip(items, sources, strict=True):
            lines.append(record(r, body))
            save(output/r["path"], body)
        return lines

    inventory = []
    with ThreadPoolExecutor(jobs) as pool:
        futures = [pool.submit(batch, group) for group in groups]
        try:
            for i, f in enumerate(futures, 1):
                inventory.extend(f.result())
                if i % 8 == 0 or i == len(groups):
                    print("Verified", len(inventory), "of", len(rows), flush=True)
        except BaseException:
            for f in futures:
                f.cancel()
            raise
    check(len(inventory) == len(rows), "count")
    table = output/"Catalog.tsv"
    save(table, ("\t".join(FIELDS)+"\n"+"".join(inventory)).encode("utf-8"))
    print("PASS", target, len(rows), file_hash(table))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("reference", type=Path, help="directory with the stage 150 Catalog.tsv")
    p.add_argument("objects", type=Path, help="the corresponding table_restore.py output")
    p.add_argument("program", type=Path, help="lean-fields or lean-fields.exe")
    p.add_argument("output", type=Path, help="new directory for listings and Catalog.tsv")
    p.add_argument("--jobs", type=int, choices=range(1, 5), default=1)
    a = p.parse_args()
    export(a.reference, a.objects, a.program, a.output, a.jobs)
