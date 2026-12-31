#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently account for every .table64 field and every remaining .hex byte."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import unpack_from
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"symbols"))
from verify_symbols import require, symbols, code_blocks

HEX = re.compile(rb"(?m)^([0-9a-f]{8})\t\.hex ([0-9a-f]{2,64})\n")


def check_strings(data, text, start, count, delta, stats):
    body = data[start:start+count]
    require(len(body) == count, "string table")
    if delta == 0:
        require(body and not body[0], "empty string at offset 0")
    stats["string_bytes"] += count
    stats["string_tables"] += 1
    if not count:
        return
    require(not body[-1], "unterminated table")
    cursor = text.index(b"%08x\t.str " % start)
    off = 0
    for word in body.split(b"\0")[:-1]:
        require(len(word) <= 4096, "long string")
        if word.startswith(b"\x7f"):
            spelling = b"\\x7f"+word[1:]
            stats["escaped_strings"] += 1
        else:
            spelling = word
        record = b'%08x\t.str %08x "%s"\n' % (start+off, off+delta, spelling)
        require(text.startswith(record, cursor), (cursor, record[:100], text[cursor:cursor+100]))
        off += len(word)+1
        cursor += len(record)
        stats["strings"] += 1
        if not word:
            stats["empty"] += 1
    require(off == count, "unaccounted string bytes")


def coff_metadata(data, text, stats):
    fields = unpack_from("<HHIIIHH", data)
    _, n, _, base, count, _, _ = fields
    pos = base+count*18
    size, = unpack_from("<I", data, pos)
    header = b"00000000\t.coff64 %04x %04x %08x %08x %08x %04x %04x\n" % fields
    require(text.startswith(b".table64 COFF\n"+header), "file header")
    cursor = len(b".table64 COFF\n")+len(header)
    stats["headers"] = 20
    stats["sections"] = n
    stats["section_bytes"] = n*40
    stats["length_records"] = 4
    for i in range(n):
        start = 20+40*i
        h = unpack_from("<8sIIIIIIHHI", data, start)
        raw, physical, addr, length, off, rel, line, nrel, nlines, flags = h
        require(not (physical or addr or line or nlines), "nonzero address or line info")
        name = raw.rstrip(b"\0")
        require(name and b"\0" not in name, start)
        if name.startswith(b"/"):
            require(name[1:].isdigit(), name)
            offset = int(name[1:])
            require(4 <= offset < size, offset)
            a = pos+offset
            name += b"\t# "+data[a:data.index(b"\0", a, pos+size)]
            stats["long_section_names"] += 1
        record = b"%08x\t.coffsec %08x %08x %08x %08x %08x %04x =%s\n" % (
            start, i+1, flags, length, off, rel, nrel, name)
        require(text.startswith(record, cursor), (i, record[:80], text[cursor:cursor+80]))
        cursor += len(record)
        if flags & 32 and off:
            stats["executable_bytes"] += length
    require(b"%08x\t.strsize %08x\n" % (pos, size) in text, "string length")
    check_strings(data, text, pos+4, size-4, 4, stats)


def elf_metadata(data, text, stats):
    fields = unpack_from("<16sHHIQQQIHHHHHH", data)
    ident, obj, machine, version, entry, ph, table, flags, eh, pe, pn, se, n, names = fields
    require(ident == b"\x7fELF\x02\x01\x01"+bytes(9) and
            (entry, ph, eh, pe, pn, se) == (0, 0, 64, 0, 0, 64), "ELF constants")
    line = b"00000000\t.elf64 %04x %04x %08x %016x %08x %04x %04x\n" % (
        obj, machine, version, table, flags, n, names)
    require(text.startswith(b".table64 ELF\n"+line), "ELF file header")
    base, size = unpack_from("<QQ", data, table+names*64+24)
    stats["headers"] = 64
    stats["sections"] = n
    stats["section_bytes"] = n*64
    cursor = text.index(b"%08x\t.elfsec " % table)
    for i in range(n):
        pos = table+i*64
        row = unpack_from("<IIQQQQIIQQ", data, pos)
        name, kind, flags, addr, off, length, link, info, align, unit = row
        require(not addr and link < n and not (align & (align-1)), pos)
        require(name < size, name)
        if name:
            label = data[base+name:data.index(b"\0", base+name, base+size)]
            require(label, pos)
            if data[base+name-1]:
                stats["section_suffixes"] += 1
        else:
            label = b"<null>"
        record = (b"%08x\t.elfsec %08x %08x %08x %016x %016x %016x %08x %08x %016x %016x"
                  b"\t# %s\n") % (pos, i, name, kind, flags, off, length, link, info, align, unit, label)
        require(text.startswith(record, cursor), (i, record[:80], text[cursor:cursor+80]))
        cursor += len(record)
        if kind == 3:
            check_strings(data, text, off, length, 0, stats)
        if flags & 4:
            stats["executable_bytes"] += length


def tables(data, text, previous=None):
    require(text.startswith(b".table64 "), "source tag")
    stats = symbols(data, b".typed64"+text[8:])
    if previous is not None:
        require(previous.startswith((b".typed64 ", b".reloc64 ")), "prior")
        for a, b in zip(code_blocks(text), code_blocks(previous), strict=True):
            require(a == b, "code changed")
    if data.startswith(b"\x7fELF"):
        elf_metadata(data, text, stats)
    else:
        coff_metadata(data, text, stats)
    require(text.count(b"\t.elf64 ")+text.count(b"\t.coff64 ") == 1, "headers")
    require(text.count(b"\t.elfsec ")+text.count(b"\t.coffsec ") == stats["sections"], "sections")
    require(text.count(b"\t.str ") == stats["strings"], "strings")
    require(text.count(b"\t.strsize ")*4 == stats["length_records"], "string sizes")
    last = 0
    for m in HEX.finditer(text):
        pos, raw = int(m[1], 16), bytes.fromhex(m[2].decode("ascii"))
        require(pos >= last and data[pos:pos+len(raw)] == raw, "data bytes")
        last = pos+len(raw)
        stats["hex_bytes"] += len(raw)
        stats["hex_lines"] += 1
    require(stats["hex_lines"] == text.count(b"\t.hex "), "hex rows")
    accounted = sum(stats[k] for k in ["hex_bytes", "headers", "section_bytes",
                                        "string_bytes", "length_records", "executable_bytes",
                                        "symbol_bytes", "record_bytes"])
    require(accounted == len(data), (accounted, len(data)))
    return stats


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("object", type=Path)
    ap.add_argument("source", type=Path)
    ap.add_argument("--previous", type=Path, help="optional .typed64 or .reloc64 comparison")
    args = ap.parse_args()
    raw, body = args.object.read_bytes(), args.source.read_bytes()
    result = tables(raw, body, args.previous.read_bytes() if args.previous else None)
    print(json.dumps(dict(result, object_sha256=sha256(raw).hexdigest(),
                          source_sha256=sha256(body).hexdigest()), sort_keys=True))
