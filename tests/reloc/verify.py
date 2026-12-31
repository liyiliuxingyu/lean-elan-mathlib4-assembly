#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check every textual relocation against the original unsorted table and names."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
import json
import zlib

COFF = {1: b"ADDR64", 2: b"ADDR32", 3: b"ADDR32NB", 4: b"REL32", 11: b"SECREL"}
ELF = {1: b"ABS64", 2: b"PC32", 4: b"PLT32", 10: b"ABS32", 11: b"32S",
       19: b"TLSGD", 20: b"TLSLD", 21: b"DTPOFF32", 23: b"TPOFF32", 42: b"REX_GOTPCRELX"}


def require(test, where):
    if not test:
        raise ValueError(where)


def coff_tables(data):
    machine, count, _, symbols, n, optional, _ = unpack_from("<HHIIIHH", data)
    require(machine == 0x8664 and optional == 0, "COFF header")
    strings = symbols + 18*n
    require(strings + unpack_from("<I", data, strings)[0] == len(data), "COFF strings")
    names, i = {}, 0
    while i < n:
        entry = symbols + 18*i
        raw, pointer = unpack_from("<II", data, entry)
        if raw:
            name = data[entry:entry+8].split(b"\0")[0]
        else:
            if not 4 <= pointer < len(data) - strings:
                # Unused empty symbols have no referenced name.
                name = b""
            else:
                start = strings + pointer
                name = data[start:data.index(b"\0", start)]
        names[i] = name
        i += data[entry+17] + 1
    require(i == n, "COFF auxiliaries")
    tables = []
    for section in range(1, count+1):
        p = 20 + 40*(section-1)
        size, base, reloc, _, number, _, flags = unpack_from("<IIIIHHI", data, p+16)
        if number:
            ext = flags & 0x01000000
            if ext:
                require(number == 65535, "COFF overflow")
                number, sym, typ = unpack_from("<IIH", data, reloc)
                require(number >= 65536 and (sym, typ) == (0, 0), "COFF marker")
            require(base and base + size <= len(data), section)
            tables.append((reloc, section, number, size, bool(flags & 0x20), bool(ext)))
    return names, tables


def elf_tables(data):
    require(data[:7] == b"\x7fELF\x02\x01\x01", "ELF header")
    require(unpack_from("<HH", data, 16) == (1, 62), "ELF architecture")
    base = unpack_from("<Q", data, 40)[0]
    stride, count, shstr = unpack_from("<HHH", data, 58)
    require(stride == 64 and base + count*stride <= len(data), "ELF sections")
    h = [unpack_from("<IIQQQQIIQQ", data, base+i*stride) for i in range(count)]
    expanded = {}
    total = 0
    for i, s in enumerate(h):
        if not s[2] & 0x800:
            continue
        require(s[1] == 1 and not s[2] & ~0x830 and s[5] >= 32 and s[4]+s[5] <= len(data),
                "compressed ELF section")
        kind, reserved, length, align = unpack_from("<IIQQ", data, s[4])
        total += length
        require(kind == 1 and not reserved and not align & (align-1) and
                0 < length <= total <= 16 * 1024**2, "ELF compression header")
        source = data[s[4]+24:s[4]+s[5]]
        require(source[0] == 0x78 and not source[1] & 32, "unsupported zlib options")
        decoder = zlib.decompressobj()
        decoded = decoder.decompress(source, length+1)
        require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail and
                len(decoded) == length, "zlib length")
        expanded[i] = length
    index, = [i for i, section in enumerate(h) if section[1] == 2]
    sym = h[index]
    require(sym[9] == 24 and sym[5] % 24 == 0, "ELF symbols")

    def name(key, pos):
        st = h[key]
        require(st[1] == 3 and pos < st[5], "ELF string table")
        start = st[4] + pos
        return data[start:data.index(b"\0", start, st[4]+st[5])]

    names, tables = {}, []
    for i in range(1, sym[5] // 24):
        off, _, _, section = unpack_from("<IBBH", data, sym[4]+i*24)
        if off:
            names[i] = name(sym[6], off)
        elif 0 < section < count:
            names[i] = name(shstr, h[section][0])
    for s in h:
        require(s[1] != 9, "ELF REL")
        if s[1] == 4 and s[5]:
            require(s[6] == index and s[9] == 24 and s[5] % 24 == 0, "ELF RELA")
            require(0 < s[7] < count and h[s[7]][1] != 8, "ELF target")
            owner = h[s[7]]
            size = expanded.get(s[7], owner[5])
            tables.append((s[4], s[7], s[5] // 24, size, bool(owner[2] & 4), False))
    return names, tables


def code_blocks(text):
    cursor = 0
    while True:
        i = text.find(b"\t.code ", cursor)
        if i == -1:
            return
        cursor = text.index(b"\t.endcode\n", i) + 10
        yield text[i-8:cursor]


def verify(obj, text, prior=None):
    elf = obj.startswith(b"\x7fELF")
    names, tables = elf_tables(obj) if elf else coff_tables(obj)
    tag = b"ELF" if elf else b"COFF"
    require(text.startswith(b".reloc64 " + tag + b"\n"), "typed header")
    require(text.endswith(b"%08x\t.end\n" % len(obj)), "object length")
    if prior is not None:
        require(prior.startswith(b".image64 " + tag + b"\n"), "prior header")
        for old, new in zip(code_blocks(prior), code_blocks(text), strict=True):
            require(old == new, "instruction or fixup note changed")
    stats = Counter(objects=1, tables=len(tables), object_bytes=len(obj), source_bytes=len(text))
    cursor = 0
    for pos, sec, n, size, code, overflow in sorted(tables):
        width = 24 if elf else 10
        stats["record_bytes"] += n * width
        if overflow:
            expected = b"%08x\t.count %08x %08x\n" % (pos, sec, n)
            cursor = text.index(expected, cursor) + len(expected)
            stats["overflow"] += 1
            n -= 1
            pos += width
        cursor = text.index(b"%08x\t.reloc " % pos, cursor)
        last = -1
        for _ in range(n):
            if elf:
                off, info, addend = unpack_from("<QQQ", obj, pos)
                ref, typ = info >> 32, info & 0xffffffff
                tail = b"%016x %s" % (addend, ELF[typ])
            else:
                off, ref, typ = unpack_from("<IIH", obj, pos)
                tail = COFF[typ]
            require(off + (8 if typ == 1 else 4) <= size, pos)
            require(names.get(ref), pos)
            row = b"%08x\t.reloc %08x %08x %08x %s\t# %s\n" % (
                pos, sec, off, ref, tail, names[ref])
            require(text.startswith(row, cursor), (pos, text[cursor:cursor+100], row[:100]))
            if off <= last:
                stats["non_increasing"] += 1
            last = off
            cursor += len(row)
            pos += width
        stats["code" if code else "data"] += n
    require(text.count(b"\t.reloc ") == stats["code"] + stats["data"], "relocation row count")
    require(text.count(b"\t.count ") == stats["overflow"], "overflow marker count")
    require(text.count(b"\t# fixup ") == stats["code"], "code references")
    return stats


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("object", type=Path)
    ap.add_argument("source", type=Path)
    ap.add_argument("--prior", type=Path, help="earlier .image64 source for instruction comparison")
    a = ap.parse_args()
    data = a.object.read_bytes()
    source = a.source.read_bytes()
    totals = verify(data, source, a.prior.read_bytes() if a.prior else None)
    print(json.dumps(dict(totals, source_sha256=sha256(source).hexdigest(),
                          object_sha256=sha256(data).hexdigest()), sort_keys=True))
