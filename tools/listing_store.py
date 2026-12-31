#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Make or expand offline instruction-listing data. No network or server required."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import zlib

PINS = {
    "Windows": "e4f7c6cd83c198a394e164bda47006067aa5ee2652f9993bc39496191104cfc4",
    "Linux": "bf829858c55300c8c33c98329592b6beb4551660c7ddd44bc1d984e1b782a53b",
}
FIXED = ("LICENSE", "Notices.zip", "Catalog.tsv", "Summary.json")


def check(ok, info):
    if not ok:
        raise ValueError(info)


def digest(data):
    return sha256(data).hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        check(f.write(data) == len(data), path)


def verify(path, pin):
    data = path.read_bytes()
    check(digest(data) == pin, path)
    return data


def inputs(root):
    inventory = (root / "Data.sha256").read_bytes()
    platform = next((t for t, h in PINS.items() if h == digest(inventory)), None)
    check(platform, "unrecognized listing inventory")
    pins = {key: h for h, key in (line.split("  ", 1) for line in inventory.decode().splitlines())}
    extra = {name: verify(root / name, pins[name]) for name in FIXED}
    extra["Data.sha256"] = inventory
    rows = list(csv.DictReader(io.StringIO(extra["Catalog.tsv"].decode()), delimiter="\t"))
    check({r["path"] for r in rows} | set(FIXED) == set(pins), "incomplete catalog")
    for row in rows:
        name = row["path"]
        check(re.fullmatch(r"[\w+.-]+/[\w+.-]+\.txt", name) and ".." not in name and
              row["view_sha256"] == pins[name] and row["target"] == platform, name)
    return platform, rows, extra


def chunks(rows):
    items = []
    size = 0
    for r in rows:
        n = int(r["view_bytes"])
        if items and (len(items) >= 128 or size + n > 16 << 20):
            yield items
            items = []
            size = 0
        items.append(r)
        size += n
    if items:
        yield items


def name(i):
    return "Parts/" + format(i, "04d") + ".js"


def header(target, i):
    return ('window.leanasmParts("' + target + '",' + str(i) + ',').encode()


def pack(raw):
    # Stable gzip header, final raw DEFLATE block, CRC32 and length.
    import struct
    obj = zlib.compressobj(5, zlib.DEFLATED, -15)
    body = obj.compress(raw) + obj.flush()
    return (b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x00\xff" + body +
            struct.pack("<II", zlib.crc32(raw), len(raw)))


def schedules(target, rows):
    for i, group in enumerate(chunks(rows)):
        yield name(i), header(target, i), group


def process(mode, source, out, workers):
    target, rows, extra = inputs(source)
    out.mkdir()
    for k, data in extra.items():
        save(out / k, data)
    make = mode == "create"
    inventory = {}
    suffix = b");\n"

    def encode(item):
        raw = verify(source / item["path"], item["view_sha256"])
        check(len(raw) == int(item["view_bytes"]), item["key"])
        if mode == "local":
            save(out / item["path"], raw)
        return base64.b64encode(pack(raw)).decode("ascii")

    def decode(pair):
        row, text = pair
        n = int(row["view_bytes"])
        data = base64.b64decode(text, validate=True)
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as f:
            raw = f.read(n + 1)
        check(len(raw) == n and digest(raw) == row["view_sha256"], row["path"])
        save(out / row["path"], raw)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for index, (path, begin, group) in enumerate(schedules(target, rows)):
            if make or mode == "local":
                payload = list(pool.map(encode, group))
                data = begin + json.dumps(payload, separators=(",", ":")).encode("ascii") + suffix
                save(out / path, data)
                inventory[path] = digest(data)
            else:
                data = (source / path).read_bytes()
                check(data.startswith(begin) and data.endswith(suffix), path)
                payload = json.loads(data[len(begin):-len(suffix)])
                check(type(payload) is list and len(payload) == len(group), path)
                list(pool.map(decode, zip(group, payload, strict=True)))
            if index % 40 == 0:
                print(mode, target, index, group[-1]["key"], flush=True)
    if inventory:
        table = "".join(h + "  " + k + "\n" for k, h in sorted(inventory.items()))
        save(out / "Parts.sha256", table.encode())
    print("PASS", target, mode, len(rows), digest(extra["Data.sha256"]), flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=["create", "local", "expand"])
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--jobs", type=int, choices=range(1, 9), default=2)
    args = cli.parse_args()
    process(args.mode, args.source.absolute(), args.output.absolute(), args.jobs)
