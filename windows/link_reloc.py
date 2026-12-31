#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Re-create 32 assembly library inputs with all regular members in .reloc64."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from lean_inputs import contents, sha
from lean_rebuild import profile
from link_sources import HERE, library_kind, short_import, data_text, require, hash_path

sys.path.insert(0, str(HERE.parent/"tests/reloc"))
from verify import verify


def invoke(*argv):
    p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, timeout=900)
    require(p.returncode == 0, f"{argv!r} {p.returncode} {p.stderr[-240:]!r}")


def export_one(key, *, inputs, previous, dest, tool, meta, old):
    original = old[key]
    name = Path(key).name
    binary = inputs/name
    source = original["source"]
    pin = meta["tools"][key]
    data = binary.read_bytes()
    require(sha(data) == pin, name)
    prior = (previous/source).read_bytes()
    require(sha(prior) == original["source_sha256"], source)
    src = BytesIO(prior)
    variant = library_kind(key, data)
    counts, stats = Counter(), Counter()
    path = dest/source
    rows = []
    with TemporaryDirectory(dir=dest) as td, path.open("xb") as out:
        for i, (nm, pos, obj, kind, spans) in enumerate(contents(key, data)):
            if i == 0:
                first = f".library {variant} {pos-60 if pos else 0:08x}\n".encode()
                require(src.readline() == first, "archive prefix")
                out.write(first)
            head = src.readline().strip().split(b" ")
            require(len(head) == 4 and head[0] == b".member" and head[3].decode("ascii") == nm
                    and int(head[1], 16) == len(obj), nm)
            before = src.read(int(head[2], 16))
            counts[kind] += 1
            if kind == "import":
                text = short_import(obj)
                require(text == before, "changed short import")
                code = other = 0
            else:
                if kind == "data":
                    require(not spans and before == data_text(obj), "data member")
                raw = Path(td)/f"{i}.o"
                listing = Path(td)/f"{i}.s"
                raw.write_bytes(obj)
                invoke(tool, "dump", raw, listing)
                text = listing.read_bytes()
                result = verify(obj, text, before if spans else None)
                require(bool(spans) == (b"\t.code " in text), "code classification")
                code, other = result["code"], result["data"]
                stats.update(result)
            row = [key, pos, nm, kind, len(obj), sha(obj), len(text), sha(text), code, other]
            rows.append("\t".join(map(str, row))+"\n")
            out.write(f".member {len(obj):08x} {len(text):08x} {nm}\n".encode("ascii"))
            out.write(text)
        require(src.read() == b".end\n" and counts == original["members"], source)
        out.write(b".end\n")
    with TemporaryDirectory(dir=dest) as td:
        out = Path(td)/name
        invoke(tool, "archive", f"{len(data):08x}", pin, path, out)
        require(out.read_bytes() == data, "archive round trip "+name)
    entry = dict(source=source, source_sha256=hash_path(path), source_bytes=path.stat().st_size,
                 size=len(data), variant=variant.strip(), members=dict(counts),
                 code_relocations=stats["code"], other_relocations=stats["data"])
    print(name, sum(counts.values()), stats["code"], stats["data"], flush=True)
    return entry, rows


def export(inputs, previous, dest, tool, jobs):
    old = json.loads((HERE/"link-sources.json").read_bytes())["inputs"]
    meta = profile()
    require(len(old) == 32, "input count")
    dest.mkdir()
    fn = partial(export_one, inputs=inputs, previous=previous, dest=dest, tool=tool, meta=meta, old=old)
    table = ["input\toffset\tmember\tkind\tbytes\tobject_sha256\ttext\ttext_sha256\tcode\tother\n"]
    entries = {}
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for key, (entry, rows) in zip(old, pool.map(fn, old), strict=True):
            entries[key] = entry
            table.extend(rows)
    table = "".join(table).encode("ascii")
    require(len(table.splitlines()) == 14002 and sum(r["code_relocations"] for r in entries.values())
            == 234639 and sum(r["other_relocations"] for r in entries.values()) == 140229, "coverage")
    record = {"schema": 2, "inputs": entries, "members_sha256": sha(table)}
    body = (json.dumps(record, indent=2, sort_keys=True)+"\n").encode("ascii")
    baseline = HERE/"link-reloc.json"
    if baseline.exists():
        require(baseline.read_bytes() == body, "reference profile")
    (dest/"MEMBERS.tsv").write_bytes(table)
    (dest/baseline.name).write_bytes(body)
    print("PASS", len(entries), "library inputs", sha(body))


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--jobs", type=int, choices=range(1, 9), default=2)
    for key in ("inputs", "previous", "tool", "out"):
        ap.add_argument("--"+key, required=True, type=Path)
    a = ap.parse_args()
    export(a.inputs.resolve(strict=True), a.previous.resolve(strict=True), a.out.resolve(),
           a.tool.resolve(strict=True), a.jobs)
