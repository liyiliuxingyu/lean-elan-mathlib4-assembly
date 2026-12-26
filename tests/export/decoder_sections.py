#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Write verified executable sections as length-prefixed blocks for decoder_check.c."""
import argparse
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from assembly_export import require
from recover_object import modules
from verify_native import verify


def sections(data, platform):
    if platform == "windows":
        require(data[:2] == b"d\x86", "expected AMD64 COFF")
        count = struct.unpack_from("<H", data, 2)[0]
        for offset in range(20, 20 + 40*count, 40):
            if struct.unpack_from("<I", data, offset+36)[0] & 0x20:
                size, start = struct.unpack_from("<II", data, offset+16)
                yield start, size
    else:
        require(platform == "linux" and data[:6] == b"\x7fELF\x02\x01", "expected x86-64 ELF")
        start = struct.unpack_from("<Q", data, 40)[0]
        count = struct.unpack_from("<H", data, 60)[0]
        for h in struct.iter_unpack("<LL4Q2L2Q", memoryview(data)[start:start+count*64]):
            if h[1] == 1 and h[2] & 4:
                yield h[4], h[5]


def export(native, out):
    native = native.resolve(strict=True)
    require(not out.resolve().is_relative_to(native), "keep output outside Native")
    meta, rows = verify(native)
    count = total = 0
    with out.open("xb") as dest:
        for row, obj in modules(native, rows):
            for start, size in sections(obj, meta["platform"]):
                require(start + size <= len(obj), "section out of bounds: " + row[0])
                if size:
                    dest.write(struct.pack("<I", size))
                    dest.write(obj[start:start+size])
                    count += 1
                    total += size
    require(count, "no executable sections")
    print(meta["platform"], len(rows), "objects,", count, "sections,", total, "code bytes")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("native", type=Path)
    cli.add_argument("out", type=Path)
    opts = cli.parse_args()
    export(opts.native, opts.out)
