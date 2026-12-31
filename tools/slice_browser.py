#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Publish verified lean-slice listings from two native archives and the function index."""
from argparse import ArgumentParser
from base64 import b64encode
from collections import Counter
import csv
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import tempfile
import zipfile

from check_exports import read_header

ROOT = Path(__file__).resolve().parents[1]
PAGES = ROOT / "tests/reloc"
TARGETS = ("Windows", "Linux")
INDEX = {
    "Modules": "03a2e8c929bcb912b52457eb0088e216c412d9c262e4275a8b184a47c4f56e07",
    "Functions": "51ad06aea3902a7a042211c145706167851fa585fa1a524acdcf250e09aa61b1",
}
NATIVE = {
    "Windows": {
        "MODULES.tsv": "9e639fd1ddd3cd66859a0e15514a32da53e5c3068ce896a1523aa7c1bbf5bfb6",
        "libLeanAsm.a": "29fae36e5b21944fdee2aa63fe93def4f7a20eb5cd6140e620d156cba08d96da"
    },
    "Linux": {
        "MODULES.tsv": "aa10873a265e544c03d3634c39aaf396fd2ac5854f9dea489d2b32cedc314d6b",
        "libLeanAsm.a": "043c717cd37c4cef07078f63bf9dd108f3af03e419f1c799b706b8772477988c"
    }
}
BODY_PIN = "3755eb6d271cc080f8e3b0d4c0f1c3bf9057b79be4a767765575194a501581a2"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def index_rows(z, key):
    name = "LeanAsm-Function-Index/" + key + ".tsv"
    with z.open(name) as stream:
        stamp = sha256()
        for block in iter(lambda: stream.read(1024**2), b""):
            stamp.update(block)
        require(stamp.hexdigest() == INDEX[key], name)
    with z.open(name) as stream:
        yield from csv.DictReader(io.TextIOWrapper(stream, encoding="utf8"), delimiter="\t")


def load_index(file):
    with zipfile.ZipFile(file) as index:
        modules = {v["module"]: v for v in index_rows(index, "Modules")}
        picked = {}
        for r in index_rows(index, "Functions"):
            if r["windows_relocations"] == r["linux_relocations"] == "0":
                picked.setdefault(r["module"], []).append(r)
    require(len(modules) == 12120 and len(picked) == 3121, "modules")
    return modules, picked


def objects(root, target, modules):
    table = (root / "MODULES.tsv").read_bytes()
    require(digest(table) == NATIVE[target]["MODULES.tsv"], "native manifest")
    with (root / "libLeanAsm.a").open("rb") as f:
        h = sha256()
        for block in iter(lambda: f.read(1024**2), b""):
            h.update(block)
        require(h.hexdigest() == NATIVE[target]["libLeanAsm.a"], "archive")
        f.seek(8)
        _, size = read_header(f.read(60))
        f.seek(size, 1)
        for row in table.decode("ascii").splitlines()[1:]:
            m, _, _, path, _, stamp, _ = row.split("\t")
            if path.startswith("programs/"):
                data = (root / path).read_bytes()
            else:
                name, size = read_header(f.read(60))
                require(name == (path + "/").encode(), path)
                data = f.read(size)
                f.seek(size % 2, 1)
            require(digest(data) == stamp == modules[m][target.lower()+"_o_sha256"], m)
            yield m, data
        require(not f.read(1), "archive tail")


def from_tool(tool):
    def extract(target, module, obj, symbols):
        with tempfile.TemporaryDirectory() as path:
            folder = Path(path)
            (folder/"Input.o").write_bytes(obj)
            for i, sym in enumerate(symbols):
                file = str(i) + ".inc"
                subprocess.run([tool, "Input.o", sym, file], cwd=folder, timeout=90, check=True,
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
                yield (folder/file).read_bytes()
    return extract


def record(r, target, data, code):
    prefix = target.lower() + "_"
    begin, size, section, count = (int(r[prefix+k]) for k in
                                   ("file_offset", "code_bytes", "section", "instructions"))
    payload = data[begin:begin+size]
    require(size > 0 and digest(payload) == r[prefix+"sha256"], "slice hash")
    require(code.endswith(b"\n") and b"\r" not in code and b"# fixup" not in code, "listing")
    locations = [int(row[:8], 16) for row in code.splitlines()]
    require(locations[0] == begin and len(locations) == count and
            all(1 <= b-a <= 15 for a, b in zip(locations, locations[1:]+[begin+size])), "boundaries")
    return [section, begin, payload.hex(), code.decode("ascii")]


def collect(windows, linux, index, extract):
    modules, picked = load_index(index)
    mod, pairs, files, rows = [], [], {}, []
    groups = Counter()
    rows.append("id\tgroup\tmodule\tsymbol\ttarget\tsection\toffset\tbytes\tlisting_lines\t"
                "object_sha256\tcode_sha256\tlisting_sha256\tlisting\n")
    win, lin = (objects(folder, t, modules) for folder, t in zip((windows, linux), TARGETS))
    seen = set()
    for (m, a), (n, b) in zip(win, lin, strict=True):
        require(m == n and m not in seen, m)
        seen.add(m)
        if m not in picked:
            continue
        group = modules[m]["group"]
        mod.append([m, group, digest(a), digest(b)])
        batch = picked[m]
        names = [r["symbol"] for r in batch]
        require(len(set(names)) == len(names), "ambiguous names")
        left = extract("Windows", m, a, names)
        right = extract("Linux", m, b, names)
        for r, x, y in zip(batch, left, right, strict=True):
            key = f"{len(pairs):05d}"
            item = [len(mod)-1, r["symbol"]]
            for j, (target, obj, listing) in enumerate(zip(TARGETS, (a, b), (x, y))):
                v = record(r, target, obj, listing)
                item.append(v)
                path = f"{target}/{key}.inc"
                files[path] = listing
                row = [key, group, m, r["symbol"], target, v[0], v[1], len(v[2])//2,
                       listing.count(b"\n"), mod[-1][j+2], r[target.lower()+"_sha256"],
                       digest(listing), path]
                rows.append("\t".join(map(str, row)) + "\n")
            pairs.append(item)
            groups[group] += 1
    require(len(seen) == 12120 and groups == dict(LeanSDK=7193, Mathlib=16478, Packages=575), groups)
    payload = json.dumps([mod, pairs], ensure_ascii=True, separators=(",", ":")).encode()
    require(digest(payload) == BODY_PIN, ("dataset hash", digest(payload)))
    files["Index.tsv"] = "".join(rows).encode()
    return payload, files


def export(payload, files, native, output):
    table = (PAGES / "Slices.html").read_text("utf8")
    require(table.count("@DATA@") == table.count("@SHA@") == 1, "template")
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", fileobj=buf, mode="wb", compresslevel=6, mtime=0) as stream:
        stream.write(payload)
    data = b64encode(buf.getvalue()).decode("ascii")
    files["Index.html"] = table.replace("@DATA@", data).replace("@SHA@", digest(payload)).encode()
    files["README.txt"] = (PAGES / "Slices.txt").read_bytes()
    files["LICENSE"] = (ROOT / "LICENSE").read_bytes()
    notices = {p.relative_to(native).as_posix(): p.read_bytes()
               for p in (native/"LICENSES").rglob("*") if p.is_file()}
    pins = {k: digest(v) for k, v in notices.items()}
    require(digest(json.dumps(pins, sort_keys=True).encode()) ==
            "36ed9d66759e31a073e968773ea1b4cb036a337fb84312117f54280d498d23a8", "licenses")
    files.update(notices)
    files["SHA256SUMS"] = "".join(f"{digest(files[k])}  {k}\n" for k in sorted(files)).encode()
    with zipfile.ZipFile(output, "x") as z:
        for k in sorted(files):
            info = zipfile.ZipInfo("LeanAsm-Slices/" + k, (2020, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, files[k], compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    with zipfile.ZipFile(output) as z:
        require(len(z.namelist()) == len(files) and
                all(z.read("LeanAsm-Slices/"+k) == v for k, v in files.items()), "archive readback")
    print(len(files), "files,", digest(output.read_bytes()), output)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ["index", "windows", "linux", "tool", "output"]:
        parser.add_argument("--"+field, type=Path, required=True)
    args = parser.parse_args()
    extract = from_tool(args.tool.resolve(strict=True))
    payload, files = collect(args.windows, args.linux, args.index, extract)
    export(payload, files, args.windows, args.output)
