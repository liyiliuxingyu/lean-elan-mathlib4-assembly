#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build local, per-module browser data from pinned exports and the paired TSV files."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
import re
import zlib

from span_catalog import GROUPS, TARGETS, INDEX_HASHES, digest, read_export, require

ROOT = Path(__file__).resolve().parents[1]
MODULES = "03a2e8c929bcb912b52457eb0088e216c412d9c262e4275a8b184a47c4f56e07"
FUNCTIONS = "51ad06aea3902a7a042211c145706167851fa585fa1a524acdcf250e09aa61b1"
FILES = ("rows", "lean", "c", "coff", "windows_asm", "windows_listing",
         "elf", "linux_asm", "linux_listing", "coff_recovered", "elf_recovered", "ranges")
DEMO = ("LakeMain", "Lean.Message", "ProofWidgets.Data.Html.Jsx", "Mathlib.Basic.Sign.Defs",
        "Mathlib.Data.Bool.Basic", "Mathlib.Data.List.SignVariations",
        "Mathlib.Tactic.Linter.TextBased.UnicodeLinter")


def encode(obj):
    return json.dumps(obj, ensure_ascii=True, separators=(",", ":")).encode("ascii")


def blob(data):
    return [len(data), digest(data), base64.b64encode(zlib.compress(data, level=6)).decode("ascii")]


def unpack(field):
    size, key, payload = field
    decoded = zlib.decompress(base64.b64decode(payload, validate=True))
    require(len(decoded) == size and digest(decoded) == key, "damaged data")
    return decoded


def put(path, data):
    with path.open("xb") as f:
        f.write(data)
    require(path.read_bytes() == data, path)


def path_for(folder, index):
    return folder/"Data"/f"{index//100:03d}"/f"{index:05d}.js"


def source_tables(root):
    meta = {}
    for target in TARGETS:
        for group in GROUPS:
            path = root/target/(group+"-index")/"INDEX.tsv"
            require(digest(path.read_bytes()) == INDEX_HASHES[target+"/"+group], path)
            with path.open(encoding="ascii", newline="") as f:
                meta[target, group] = {row["module"]: row for row in csv.DictReader(f, delimiter="\t")}
    return meta


def load(index, root, meta, mod):
    name, group = mod["module"], mod["group"]
    with (index/"Functions.tsv").open("rb") as f:
        f.seek(int(mod["index_offset"]))
        raw = f.read(int(mod["index_bytes"]))
    data = [raw]
    for k, target in enumerate(TARGETS):
        info = meta[target, group][name]
        folder = root/target/(group+"-index")
        require(info["object_sha256"] == mod[target.lower()+"_o_sha256"] == info["direct_sha256"],
                target, name)
        require(info["c_sha256"] == mod["c_sha256"] and info["lean_sha256"] == mod["lean_sha256"], name)
        if not k:
            data.extend(read_export(folder, info, suffix) for suffix in (".lean", ".c"))
        data.extend(read_export(folder, info, suffix) for suffix in (".o", ".s", ".disasm.txt"))
    require(len(data) == len(FILES)-3, "data layout")
    return data


LABEL = re.compile(rb"^([A-Za-z_]\w*):\n", re.M)


def recovered_fields(recovered, original_id, names, objects):
    """Resolve a label in a freshly reassembled file, independently of the compiler text."""
    ranges = [[] for _ in names]
    values = []
    for target, candidate in zip(TARGETS, objects, strict=True):
        directory = recovered/target/f"{original_id:05d}"
        require((directory/"Rebuilt.o").read_bytes() == candidate, target, original_id)
        code = (directory/"Recovered.s").read_bytes()
        spans = {}
        wanted = set(names)
        for m in LABEL.finditer(code):
            if m[1] not in wanted:
                continue
            require(m[1] not in spans, "duplicate code label", m[1])
            end = code.find(b"\n\n", m.end())
            require(end > m.end(), "function block", target, original_id, m[1])
            spans[m[1]] = m.start(), end-m.start()
        require(spans.keys() == wanted, "missing code label", target, original_id)
        for name, positions in zip(names, ranges, strict=True):
            positions.extend(spans[name])
        values.append(code)
    return [*values, encode(ranges)]


def module_block(root, index, meta, folder, recovered, task):
    number, (original_id, mod) = task
    name = mod["module"]
    data = load(index, root, meta, mod)
    labels = [row.split(b"\t", 2)[1] for row in data[0].splitlines()]
    count = len(labels)
    require(count == int(mod["functions"]) and count == len(set(labels)), name)
    require(all(re.fullmatch(rb"\w+", label) for label in labels), name)
    data.extend(recovered_fields(recovered, original_id, labels, (data[3], data[6])))
    blocks = [blob(item) for item in data]
    # Only the integer module id, ASCII digests and base64 appear in script files.
    payload = b"window.leanRows("+str(number).encode()+b","+encode(blocks)+b");\n"
    path = path_for(folder, number)
    put(path, payload)
    require(all(unpack(part) == value for part, value in zip(blocks, data, strict=True)), name)
    return ([name, mod["group"], mod["package"], count, digest(payload)],
            b"\n".join(labels)+b"\n", list(map(len, data)), len(payload))


def prepare(root, index, folder, recovered, jobs=4, small=False):
    for key, value in (("Functions", FUNCTIONS), ("Modules", MODULES)):
        require(digest((index/(key+".tsv")).read_bytes()) == value, key)
    with (index/"Modules.tsv").open(encoding="ascii", newline="") as f:
        mods = [(i, row) for i, row in enumerate(csv.DictReader(f, delimiter="\t"))
                if not small or row["module"] in DEMO]
    require(len(mods) == (len(DEMO) if small else 12120), "module count")
    meta = source_tables(root)
    folder.mkdir()
    (folder/"Data").mkdir()
    for n in range(0, len(mods), 100):
        path_for(folder, n).parent.mkdir()
    names, records = bytearray(), []
    stats = dict.fromkeys(FILES, 0)
    size = count = 0

    def one(task):
        return module_block(root, index, meta, folder, recovered, task)

    with ThreadPoolExecutor(jobs) as pool:
        for i, (entry, symbols, totals, length) in enumerate(pool.map(one, enumerate(mods)), 1):
            records.append(entry)
            names.extend(symbols)
            count += entry[3]
            size += length
            for key, value in zip(FILES, totals, strict=True):
                stats[key] += value
            if i % 500 == 0 or i == len(mods):
                print(f"Checked {i} modules, {count} public symbols, {size} bytes", flush=True)
    require(small or count == 517741, count)
    require(names.count(10) == count, "catalog length")
    encoded = blob(names)
    require(unpack(encoded) == names, "catalog bytes")
    catalog = b"window.leanCatalog("+encode([records, encoded])+b");\n"
    put(folder/"Catalog.js", catalog)
    info = dict(modules=len(mods), functions=count, catalog_bytes=len(catalog),
                catalog_sha256=digest(catalog), module_bytes=size, decoded=stats)
    put(folder/"Summary.json", (json.dumps(info, indent=2, sort_keys=True)+"\n").encode())
    return info


def notices(root, folder):
    seen = {}
    for group in GROUPS:
        sources = root/"Windows"/(group+"-index")/"LICENSES"
        for path in sorted(sources.rglob("*")):
            if path.is_file():
                key = path.relative_to(sources)
                data = path.read_bytes()
                require(seen.setdefault(key, data) == data, key)
    for key, value in seen.items():
        dest = folder/"LICENSES"/key
        dest.parent.mkdir(parents=True, exist_ok=True)
        put(dest, value)
    put(folder/"LICENSE", (ROOT/"LICENSE").read_bytes())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", required=True, type=Path)
    p.add_argument("--index", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--recovered", required=True, type=Path)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--demo", action="store_true")
    args = p.parse_args()
    require(1 <= args.jobs <= 16, "job count")
    prepare(args.root, args.index, args.out, args.recovered, args.jobs, args.demo)
    notices(args.root, args.out)
    put(args.out/"Index.html", (ROOT/"tools/Functions.html").read_bytes())
    put(args.out/"README.txt", b"\xef\xbb\xbf"+(ROOT/"tools/Functions.txt").read_bytes())
    print("PASS -", args.out)


if __name__ == "__main__":
    main()
