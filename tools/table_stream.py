#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Frame trusted local samples for lean-table. Stored bytes never select a path."""
from argparse import ArgumentParser
from pathlib import Path
from struct import pack, unpack_from

MAGIC = {"objects": b"LEANOBJS", "text": b"LEANTEXT"}
LIMIT = {"objects": 32 << 20, "text": 96 << 20}
CAP = 192 << 20
COUNT = 8192


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def encode(kind, parts):
    require(0 < len(parts) <= COUNT, "count")
    limit = LIMIT[kind]
    size = 16
    for body in parts:
        require(0 < len(body) <= limit, "entry size")
        size += 4+len(body)
        require(size <= CAP, "stream size")
    chunks = [pack("<8sII", MAGIC[kind], len(parts), 0)]
    for body in parts:
        chunks.extend([pack("<I", len(body)), body])
    return b"".join(chunks)


def decode(kind, stream):
    require(16 <= len(stream) <= CAP, "stream size")
    magic, n, reserved = unpack_from("<8sII", stream)
    require(magic == MAGIC[kind] and 0 < n <= COUNT and reserved == 0, "signature or count")
    start = 16
    entries = []
    for i in range(n):
        require(start+4 <= len(stream), "length")
        size, = unpack_from("<I", stream, start)
        start += 4
        require(0 < size <= LIMIT[kind] and size <= len(stream)-start, (i, "entry size"))
        entries.append(stream[start:start+size])
        start += size
    require(start == len(stream), "trailing bytes")
    return entries


def main():
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("pack")
    p.add_argument("kind", choices=MAGIC)
    p.add_argument("output", type=Path)
    p.add_argument("input", type=Path, nargs="+")
    p = commands.add_parser("unpack")
    p.add_argument("kind", choices=MAGIC)
    p.add_argument("stream", type=Path)
    p.add_argument("folder", type=Path)
    a = parser.parse_args()
    if a.command == "pack":
        require(0 < len(a.input) <= COUNT, "input count")
        sizes = [path.stat().st_size for path in a.input]
        require(all(0 < n <= LIMIT[a.kind] for n in sizes) and
                16+4*len(sizes)+sum(sizes) <= CAP, "input size")
        data = encode(a.kind, [p.read_bytes() for p in a.input])
        with a.output.open("xb") as out:
            out.write(data)
        print(len(a.input), "records", len(data), "bytes")
    else:
        require(a.stream.stat().st_size <= CAP, "stream size")
        records = decode(a.kind, a.stream.read_bytes())
        a.folder.mkdir()
        suffix = "s" if a.kind == "text" else "o"
        for i, entry in enumerate(records):
            with (a.folder/f"{i:04d}.{suffix}").open("xb") as out:
                out.write(entry)
        print(len(records), "records extracted")


if __name__ == "__main__":
    main()
