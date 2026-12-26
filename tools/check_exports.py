#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently compare an embedded GNU index to defined COFF or ELF symbols."""
import argparse
from pathlib import Path
from struct import Struct

from assembly_export import require


def cstring(data, at, end):
    stop = data.find(b"\0", at, end)
    require(at < stop < end, "bad symbol name")
    return data[at:stop]


def coff_exports(data):
    """Walk COFF records, skipping each primary record's auxiliary entries."""
    header = Struct("<HHIIIHH")
    symbol = Struct("<8sIhHBB")
    require(len(data) >= header.size, "short COFF")
    machine, sections, _, offset, count, optional, _ = header.unpack_from(data)
    end = offset + count * symbol.size
    require(machine == 0x8664 and not optional and 20 + sections * 40 <= offset
            and end + 4 <= len(data), "unsupported COFF format")
    limit = end + int.from_bytes(data[end:end+4], "little")
    require(end + 4 <= limit <= len(data), "short COFF string table")
    while offset < end:
        name, _, section, _, storage, aux = symbol.unpack_from(data, offset)
        offset += (1 + aux) * symbol.size
        require(offset <= end, "bad auxiliary symbol count")
        if storage == 2 and section > 0:
            require(section <= sections, "bad COFF section")
            if name[:4] == b"\0" * 4:
                pos = int.from_bytes(name[4:], "little")
                require(pos >= 4, "bad COFF string offset")
                yield cstring(data, end + pos, limit)
            else:
                yield name.split(b"\0", 1)[0]


def elf_exports(data):
    """Use the symbol table's linked string table, independent of section names."""
    section = Struct("<IIQQQQIIQQ")
    symbol = Struct("<IBBHQQ")
    require(len(data) >= 64 and data[:7] == b"\x7fELF\x02\x01\x01"
            and data[16:20] == b"\x01\0\x3e\0", "unsupported ELF format")
    offset = int.from_bytes(data[40:48], "little")
    stride, count = Struct("<HH").unpack_from(data, 58)
    require(stride == section.size and offset + count * stride <= len(data), "bad section table")
    headers = [section.unpack_from(data, offset + i * stride) for i in range(count)]
    tables = [s for s in headers if s[1] == 2]
    require(len(tables) == 1, "missing or duplicate .symtab")
    _, _, _, _, start, size, link, local, _, step = tables[0]
    require(step == symbol.size and size % step == 0 and 0 < local <= size // step
            and start + size <= len(data) and link < count, "bad ELF symbol table")
    strings = headers[link]
    base, length = strings[4:6]
    require(strings[1] == 3 and base + length <= len(data), "bad ELF string table")
    for pos in range(start + local * step, start + size, step):
        name, info, _, index, _, _ = symbol.unpack_from(data, pos)
        if info >> 4 in (1, 2) and index != 0:
            require(index < count and name < length, "bad ELF definition")
            yield cstring(data, base + name, base + length)


def read_header(h):
    require(len(h) == 60 and h[58:] == b"\x60\n" and h[48:58].strip().isdigit(), "bad ar header")
    return h[:16].rstrip(), int(h[48:58])


def audit_exports(stream, platform):
    """Require exact symbol order, byte spelling and corresponding member offsets."""
    exports = {"windows": coff_exports, "linux": elf_exports}[platform]
    require(stream.read(8) == b"!<arch>\n", "not a GNU archive")
    label, size = read_header(stream.read(60))
    require(label == b"/" and 8 < size <= 64 * 1024**2 and size % 2 == 0, "bad index size")
    index = stream.read(size)
    require(len(index) == size, "short archive index")
    word = Struct(">I")
    count = word.unpack_from(index)[0]
    names = 4 + count * 4
    require(count and names < size, "bad symbol count")
    members = n = total = 0
    while h := stream.read(60):
        address = stream.tell() - len(h)
        key, length = read_header(h)
        require(key == f"m{members:06d}.o/".encode() and 0 < length <= 16 * 1024**2,
                "invalid member name or size")
        data = stream.read(length)
        require(len(data) == length and (length % 2 == 0 or stream.read(1) == b"\n"),
                "truncated or unpadded object")
        first = n
        for name in exports(data):
            require(n < count and word.unpack_from(index, 4 + n * 4)[0] == address,
                    "wrong member offset at export %d" % n)
            require(index.startswith(name + b"\0", names), "wrong symbol at export %d" % n)
            n += 1
            names += len(name) + 1
        require(n > first, "missing external definition")
        total += length
        members += 1
    require(n == count and index[names:] == b"\0" * (names % 2), "extra index entries")
    return dict(members=members, member_bytes=total, exports=n, index_bytes=size)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform", choices=("windows", "linux"))
    parser.add_argument("library", type=Path)
    args = parser.parse_args()
    with args.library.open("rb") as f:
        print(audit_exports(f, args.platform))
