#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify .field64 records from the original object. Independently project to .table64."""
from argparse import ArgumentParser
from bisect import bisect_right
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import iter_unpack, unpack_from
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tables"))
from verify_tables import tables, require

OPS = {0: b"PUSH_NONVOL", 1: b"ALLOC_LARGE", 2: b"ALLOC_SMALL", 3: b"SET_FPREG",
       4: b"SAVE_NONVOL", 5: b"SAVE_REG_FAR", 8: b"SAVE_XMM128",
       9: b"SAVE_XMM_FAR", 10: b"MACHFRAME"}
PRINT = re.compile(rb'[\x20-\x21\x24-\x5b\x5d-\x7e]{1,128}')
ZERO = re.compile(rb'\x00+')


def regions(data, stats):
    occupied, spans = [], []
    starts = defaultdict(set)
    sites = {}
    is_elf = data[:4] == b"\x7fELF"
    symbols = set()

    def occupy(p, n):
        if n:
            occupied.append((p, p+n))

    if is_elf:
        hdr, = unpack_from("<Q", data, 40)
        nsec, names = unpack_from("<HH", data, 60)
        occupy(0, 64)
        occupy(hdr, 64*nsec)
        entries = list(iter_unpack("<IIQQQQIIQQ", data[hdr:hdr+64*nsec]))
        base = entries[names][4]
        for i, (nm, ty, flags, addr, off, size, link, info, align, unit) in enumerate(entries):
            if ty == 8 or not size:
                continue
            occupy(off, size)
            if ty == 4:
                target = entries[info]
                if not target[2] & (0x800 | 4):
                    for value, code, ref, _ in iter_unpack("<QIIq", data[off:off+size]):
                        sites[target[4]+value] = 8 if code == 1 else 4
            elif ty == 2:
                symbols.update(range(size//24))
            elif ty != 3 and not flags & 4:
                label = data[base+nm:data.index(0, base+nm)]
                mode = {17: "group", 14: "initptr", 0x6fff4c03: "uleb"}.get(ty, "data")
                if flags & 0x800:
                    mode = "compressed"
                spans.append((off, off+size, i, label, mode))
    else:
        nsec, _, table, count = unpack_from("<HIII", data, 2)
        base = table+18*count
        occupy(0, 20+40*nsec)
        occupy(table, len(data)-table)
        pos = 0
        while pos < count:
            symbols.add(pos)
            pos += 1 + data[table+18*pos+17]
        for i in range(1, nsec+1):
            label, _, _, size, off, rel, _, nr, _, flags = unpack_from(
                "<8sIIIIIIHHI", data, 20+40*(i-1))
            label = label.rstrip(b"\0")
            if label.startswith(b"/"):
                p = base+int(label[1:])
                label = data[p:data.index(0, p)]
            if label.startswith(b".pdata"):
                mode = "pdata"
            elif label.startswith(b".xdata"):
                mode = "xdata"
            elif label == b".llvm_addrsig":
                mode = "uleb"
            else:
                mode = "data"
            if size and off:
                occupy(off, size)
                if not flags & 32:
                    spans.append((off, off+size, i, label, mode))
            if not nr:
                continue
            skip = int(bool(flags & 0x1000000))
            if skip:
                nr, = unpack_from("<I", data, rel)
            occupy(rel, nr*10)
            if flags & 32:
                continue
            if mode == "pdata":
                require(not skip and nr*4 == size and size % 12 == 0, i)
            for j in range(skip, nr):
                loc, ref, ty = unpack_from("<IIH", data, rel+10*j)
                sites[off+loc] = 8 if ty == 1 else 4
                if mode == "pdata":
                    require(loc == j*4 and ty == 3, (i, loc))
                    if j % 3 == 2:
                        value, sec = unpack_from("<Ih", data, table+18*ref+8)
                        delta, = unpack_from("<I", data, off+loc)
                        addr = value+delta
                        require(addr % 4 == 0, addr)
                        if addr in starts[sec]:
                            stats["shared_unwind"] += 1
                        starts[sec].add(addr)
        sections = {i: end-off for off, end, i, label, mode in spans if mode == "xdata"}
        require(set(starts) <= set(sections), "unwind section reference")
        for i, refs in starts.items():
            require(max(refs) < sections[i], i)
    last = 0
    for a, b in sorted(occupied)+[(len(data), len(data))]:
        require(last <= a <= b <= len(data), (last, a, b))
        if last < a:
            require(not any(data[last:a]), "nonzero padding")
            spans.append((last, a, 0, None, "pad"))
        last = b
    return sorted(spans), sites, starts, symbols, nsec


def ordinary(data, begin, end, fix, points):
    pos = begin
    while pos < end:
        if pos in fix:
            size = fix[pos]
            require(pos+size <= end, pos)
            value = int.from_bytes(data[pos:pos+size], "little")
            yield pos, (b".fix32 %08x" if size == 4 else b".fix64 %016x") % value, size
            pos += size
            continue
        j = bisect_right(points, pos)
        stop = min(end, points[j]) if j < len(points) else end
        zeros = ZERO.match(data, pos, stop)
        literal = PRINT.match(data, pos, stop)
        if zeros and (zeros.end() == end or zeros.end()-pos >= (4 if end-pos <= 128 else 16)):
            size = zeros.end()-pos
            yield pos, b".zero %08x" % size, size
        elif literal and (literal.end()-pos >= 12 or
                          literal.end()-pos >= 3 and literal.end()+1 >= end):
            zero = literal.end() < stop and not data[literal.end()]
            size = literal.end()-pos+int(zero)
            yield pos, (b'.asciz "' if zero else b'.ascii "')+literal[0]+b'"', size
        elif stop-pos >= 16:
            size = min((stop-pos)//8, 16)*8
            values = [b"%016x" % q for q, in iter_unpack("<Q", data[pos:pos+size])]
            yield pos, b".quads "+b" ".join(values), size
        else:
            size = min(8, 1 << ((stop-pos).bit_length()-1))
            spec = {1: b".byte %02x", 2: b".word %04x", 4: b".long %08x", 8: b".quad %016x"}
            value = int.from_bytes(data[pos:pos+size], "little")
            yield pos, spec[size] % value, size
        pos += size


def unwind(data, p, end, sites, points, stats):
    require(p+4 <= end, "unwind header")
    first, length, slots, frame = data[p:p+4]
    require(first in (1, 9, 25), "unwind flags")
    yield p, b".unwind %02x %02x %02x %02x %02x %02x" % (
        first & 7, first >> 3, length, slots, frame & 15, frame >> 4), 4
    stats["code_slots"] += slots
    p += 4
    limit = p+2*slots
    require(limit <= end, "unwind slots")
    last = length
    while p < limit:
        at, byte = data[p:p+2]
        op, info = byte & 15, byte >> 4
        require(at <= last and op in OPS and (op != 1 or info < 2), p)
        last = at
        size = 4 if op in (4, 8) or (op, info) == (1, 0) else (
            6 if op in (5, 9) or op == 1 else 2)
        require(p+size <= limit, "unwind operand")
        row = {2: b".uwop", 4: b".uwop2", 6: b".uwop3"}[size]
        row += b" %02x %s %02x" % (at, OPS[op], info)
        if size > 2:
            row += (b" %04x" if size == 4 else b" %08x") % int.from_bytes(data[p+2:p+size], "little")
        stats[OPS[op].decode()] += 1
        yield p, row, size
        p += size
    if slots & 1:
        if p < end:
            require(data[p:p+2] == b"\0\0" and p+2 <= end, "unwind alignment")
            yield p, b".uwpad 0000", 2
            p += 2
        else:
            stats["unaligned_terminal"] += 1
    if first != 1:
        require(p+4 <= end, "handler")
        yield p, b".handler %08x" % unpack_from("<I", data, p), 4
        p += 4
    yield from ordinary(data, p, end, sites, points)


def rows(data, span, sites, points, starts, symbols, nsec, stats):
    a, b, ident, label, mode = span
    if mode == "pad":
        yield a, b".pad %08x" % (b-a), b-a
        return
    yield a, b".payload %08x %08x\t# %s" % (ident, b-a, label), 0
    if mode == "pdata":
        for p in range(a, b, 12):
            fields = unpack_from("<III", data, p)
            require(fields[1] > fields[0], p)
            yield p, b".pdata %08x %08x %08x" % fields, 12
    elif mode == "xdata":
        cuts = sorted({a+k for k in starts[ident]} | {a, b})
        for p, q in zip(cuts, cuts[1:]):
            yield from unwind(data, p, q, sites, points, stats)
    elif mode == "uleb":
        p, value, shift = a, 0, 0
        for j in range(a, b):
            c = data[j]
            require(shift < 28 or c <= 15, j)
            value |= (c & 127) << shift
            if c & 128:
                shift += 7
                continue
            require(c or not shift, "non-minimal ULEB")
            if value not in symbols:
                stats["index_not_primary"] += 1
            yield p, b".uleb128 %08x" % value, j+1-p
            p, value, shift = j+1, 0, 0
        require(p == b, p)
    elif mode == "group":
        require((b-a) % 4 == 0 and b-a >= 8, "group")
        for p in range(a, b, 4):
            value, = unpack_from("<I", data, p)
            require(value == 1 if p == a else 0 < value < nsec, p)
            yield p, (b".group %08x" if p == a else b".member %08x") % value, 4
    elif mode == "initptr":
        for p in range(a, b, 8):
            yield p, b".initptr %016x" % unpack_from("<Q", data, p), 8
    else:
        if mode == "compressed":
            yield a, b".chdr %08x %08x %016x %016x" % unpack_from("<IIQQ", data, a), 24
            a += 24
        yield from ordinary(data, a, b, sites, points)


def fields(data, text, previous=None):
    require(text.startswith(b".field64 ") and b"\t.hex " not in text, "field source")
    stats = Counter()
    spans, fixes, starts, symbols, count = regions(data, stats)
    points = sorted(fixes)
    output = [b".table64"]
    cursor = 8
    last = start = None

    def legacy():
        for p in range(start, last, 32):
            output.append(b"%08x\t.hex " % p+data[p:min(p+32, last)].hex().encode()+b"\n")

    for span in spans:
        a, b, _, _, mode = span
        if last is not None and a == last:
            spot = cursor
        else:
            if last is not None:
                legacy()
            spot = text.index(b"%08x\t." % a+(b"pad " if mode == "pad" else b"payload "), cursor)
            output.append(text[cursor:spot])
            start = a
        cursor = spot
        here = a
        stats["padding_bytes" if mode == "pad" else "payload_bytes"] += b-a
        for offset, body, n in rows(data, span, fixes, points, starts, symbols, count, stats):
            line = b"%08x\t" % offset+body+b"\n"
            require(offset == here and text.startswith(line, cursor),
                    (offset, text[cursor:cursor+80], line[:80]))
            here += n
            cursor += len(line)
            name = body.split(b" ", 1)[0][1:].decode("ascii")
            stats[name+"_rows"] += 1
            stats[name+"_field_bytes"] += n
        require(here == b, span)
        last = b
    if last is not None:
        legacy()
    output.append(text[cursor:])
    projection = b"".join(output)
    if previous is not None:
        require(previous == projection, "earlier .table64 listing")
    base = tables(data, projection)
    require(base["hex_bytes"] == stats["payload_bytes"]+stats["padding_bytes"], "coverage")
    require(text.count(b"\t.payload ") == stats["payload_rows"], "section count")
    base["legacy_bytes"] = base["source_bytes"]
    base["source_bytes"] = len(text)
    base["legacy_hex_bytes"] = base.pop("hex_bytes", 0)
    base["legacy_hex_lines"] = base.pop("hex_lines", 0)
    stats += base
    return stats


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("object", type=Path)
    ap.add_argument("source", type=Path)
    ap.add_argument("--previous", type=Path, help="corresponding .table64 listing")
    a = ap.parse_args()
    raw, body = a.object.read_bytes(), a.source.read_bytes()
    result = fields(raw, body, a.previous.read_bytes() if a.previous else None)
    print(json.dumps(dict(result, object_sha256=sha256(raw).hexdigest(),
                          source_sha256=sha256(body).hexdigest()), sort_keys=True))
