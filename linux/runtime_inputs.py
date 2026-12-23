#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Prepare the pinned headers, shared libraries and CaDiCaL sources without installing them."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tarfile
import tempfile
from urllib.request import urlopen
import zlib

HERE = Path(__file__).resolve().parent
BASE = "https://dl-cdn.alpinelinux.org/alpine/v3.22/main/x86_64/"
# Canonical map of every extracted regular file, not just the input package list.
INPUT_LOCK = "06fb2ff0d430cba6624809ae7b0a936108849a64b5dd8311021508656a310438"
sys.path.insert(0, str(HERE.parent / "tools"))
from cadical_source import CADICAL, CADICAL_URL, CADICAL_SHA256, source_files


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(doc):
    return (json.dumps(doc, sort_keys=True, indent=2) + "\n").encode()


def packages():
    with (HERE / "alpine-packages.tsv").open(encoding="utf-8", newline="") as stream:
        table = {r["name"] + "-" + r["version"] + ".apk": r["sha256"]
                 for r in csv.DictReader(stream, delimiter="\t")}
    require(len(table) == 18 and all(re.fullmatch(r"[\w.+-]+\.apk", p)
            and re.fullmatch("[a-f0-9]{64}", h) for p, h in table.items()), "bad Alpine list")
    return table


def fetch(path, url, h, download):
    if not path.exists():
        require(download, "missing local input: " + path.name)
        with urlopen(url, timeout=120) as stream:
            data = stream.read(32 << 20)
        require(digest(data) == h, "wrong download: " + path.name)
        with path.open("xb") as f:
            f.write(data)
    data = path.read_bytes()
    require(digest(data) == h, "checksum mismatch: " + path.name)
    return data


def payload(data):
    # Alpine v2 APKs contain signature, metadata and payload gzip streams.
    for _ in range(3):
        decoder = zlib.decompressobj(zlib.MAX_WBITS | 16)
        contents = decoder.decompress(data)
        require(decoder.eof, "incomplete APK")
        data = decoder.unused_data
    require(not data, "unexpected APK trailer")
    return contents


def path_under(folder, key):
    require(isinstance(key, str) and not re.search(r'[\x00-\x1f\\:*?"<>|]', key)
            and not set(key.split("/")).intersection(("", ".", "..")), "invalid input path")
    dst = folder / key
    require(dst.resolve().is_relative_to(folder), "external file")
    return dst


def prepare(cache, dest, download):
    hashes = {}

    def store(key, data):
        path = path_under(dest, key)
        checksum = digest(data)
        if key in hashes:
            require(hashes[key] == checksum, "conflicting package file " + key)
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(data)
        hashes[key] = checksum

    table = packages()
    for name, h in sorted(table.items()):
        archive = payload(fetch(cache / name, BASE + name, h, download))
        with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as t:
            for item in t:
                key = item.name
                if not item.isfile() or not key.startswith(("usr/include/", "lib/", "usr/lib/",
                                                             "usr/share/licenses/")):
                    continue
                # The unused netfilter tree has names differing only in case.
                if key.endswith((".la", ".pc")) or key.startswith("usr/include/linux/netfilter"):
                    continue
                store("sysroot/" + key, t.extractfile(item).read())
        print("Verified", name, flush=True)
    data = fetch(cache / CADICAL, CADICAL_URL, CADICAL_SHA256, download)
    for key, content in source_files(data).items():
        store("cadical/" + key, content)
    require("cadical/src/cadical.hpp" in hashes and "cadical/src/kitten.c" in hashes,
            "missing solver sources")
    manifest = canonical(dict(schema=1, packages=table, cadical=CADICAL_SHA256, files=hashes))
    require(digest(manifest) == INPUT_LOCK, "different extracted sysroot or solver")
    (dest / "INPUTS.json").write_bytes(manifest)


def verify(folder):
    data = (folder / "INPUTS.json").read_bytes()
    require(digest(data) == INPUT_LOCK, "different input manifest")
    meta = json.loads(data)
    require(meta["schema"] == 1 and meta["packages"] == packages() and
            meta["cadical"] == CADICAL_SHA256, "wrong input versions")
    files = meta["files"]
    require(set(files) == {p.relative_to(folder).as_posix() for p in folder.rglob("*")
                            if p.is_file() and p != folder / "INPUTS.json"}, "unexpected input set")
    for key, h in files.items():
        require(digest(path_under(folder, key).read_bytes()) == h, "modified input " + key)
    return meta


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True, help="APK and source download cache")
    parser.add_argument("--out", type=Path, required=True, help="new input folder")
    parser.add_argument("--fetch", action="store_true", help="download missing pinned archives")
    opts = parser.parse_args()
    out = opts.out.resolve()
    cache = opts.cache.resolve()
    require(not out.exists() and not out.is_relative_to(cache) and not cache.is_relative_to(out),
            "choose a separate new output directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        root = Path(tmp) / "inputs"
        prepare(cache, root, opts.fetch)
        result = verify(root)
        root.rename(out)
    print("Checked", len(result["files"]), "Linux inputs")
