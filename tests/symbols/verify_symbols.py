#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently derive .typed64 rows from x86-64 symbol tables in file order."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"reloc"))
from verify import require, verify, code_blocks

STORAGE = {2: b"EXTERNAL", 3: b"STATIC", 6: b"LABEL", 103: b"FILE",
           104: b"SECTION", 105: b"WEAK"}
TYPES = {0: b"NONE", 32: b"FUNCTION"}
COMDAT = {0: b"NONE", 1: b"NODUPLICATES", 2: b"ANY", 5: b"ASSOCIATIVE"}
BIND = {0: b"LOCAL", 1: b"GLOBAL", 2: b"WEAK"}
KIND = {0: b"NOTYPE", 1: b"OBJECT", 2: b"FUNC", 3: b"SECTION", 4: b"FILE", 6: b"TLS"}
VIS = {0: b"DEFAULT", 2: b"HIDDEN"}


def coff(obj, stats):
    nsec, = unpack_from("<H", obj, 2)
    start, n = unpack_from("<II", obj, 8)
    table = start+18*n
    require(table+unpack_from("<I", obj, table)[0] == len(obj), "COFF strings")
    stats["slots"] = n
    stats["symbol_bytes"] = n*18
    primaries, aliases = set(), []

    def name(field):
        if field[:4] != bytes(4):
            word = field.rstrip(b"\0")
            require(word and b"#" not in word and min(word) >= 33 and max(word) <= 126, word[:64])
            return b"="+word
        off, = unpack_from("<I", field, 4)
        pos = table+off
        require(4 <= off and pos < len(obj) and not any(field[8:]), off)
        word = obj[pos:obj.index(b"\0", pos)]
        if off > 4 and obj[pos-1]:
            stats["suffixes"] += 1
        if word[:1] == b"\x7f":
            stats["escaped"] += 1
            word = b"\\x7f"+word[1:]
        require(word and len(word) <= 4100 and min(word) >= 32 and max(word) <= 126, off)
        return b"@%08x\t# %s" % (off, word)

    i = 0
    while i < n:
        pos = start+i*18
        primaries.add(i)
        field, value, sec, ty, cl, count = unpack_from("<8sIhHBB", obj, pos)
        require(-2 <= sec <= nsec and count+i < n, i)
        stats["primary"] += 1
        stats["auxiliary"] += count
        yield b"%08x\t.coffsym %08x %04x %s %s %08x %02x %s\n" % (
            pos, i, sec & 65535, STORAGE[cl], TYPES[ty], value, count, name(field))
        if count:
            a = pos+18
            if cl == 103:
                require(sec == -2 and ty == 0 and count <= 3, "file")
                file = obj[a:a+18*count]
                stats["file_records"] += 1
                if file[:4] == bytes(4):
                    require(count == 1, "long file")
                    stats["file_refs"] += 1
                yield b"%08x\t.auxfile%d %08x %s\n" % (a, count, i+1, name(file))
            elif cl == 105:
                ref, search = unpack_from("<II", obj, a)
                aliases.append((i, ref))
                require(count == 1 and not sec and not ty and search == 3 and
                        not any(obj[a+8:a+18]), "weak alias")
                stats["weak_records"] += 1
                yield b"%08x\t.auxweak %08x %08x %08x\n" % (a, i+1, ref, search)
            elif ty == 32:
                fields = unpack_from("<IIIIH", obj, a)
                require(count == 1 and cl in (2, 3) and sec > 0 and not fields[4] and
                        fields[3] <= n, "function")
                stats["function_records"] += 1
                yield b"%08x\t.auxfunc %08x %08x %08x %08x %08x\n" % (a, i+1, *fields[:4])
            else:
                length, nr, nl, crc, num, sel, pad, hi = unpack_from("<IHHIHBBH", obj, a)
                require(count == 1 and cl == 3 and 0 < sec <= nsec and not pad and
                        not hi and num <= nsec and (sel != 5 or num not in (0, sec)), "section")
                header = 20 + 40*(sec-1)
                require(nr == unpack_from("<H", obj, header+32)[0], "section relocation count")
                if length != unpack_from("<I", obj, header+16)[0]:
                    stats["different_section_lengths"] += 1
                stats["section_records"] += 1
                yield b"%08x\t.auxsect %08x %08x %04x %04x %08x %04x %s %04x\n" % (
                    a, i+1, length, nr, nl, crc, num, COMDAT[sel], hi)
        else:
            require(sec != -2 and cl not in (103, 105), i)
        i += count+1
    require(i == n and all(index != ref and ref in primaries for index, ref in aliases), "COFF")


def elf(obj, stats):
    base, = unpack_from("<Q", obj, 40)
    count, shstr = unpack_from("<HH", obj, 60)
    headers = [unpack_from("<IIQQQQIIQQ", obj, base+64*k) for k in range(count)]
    tab, = (s for s in headers if s[1] == 2)
    start, length, names, local = tab[4:8]
    require(tab[-1] == 24 and length % 24 == 0 and 0 < local <= length//24, "ELF symbols")
    require(obj[start:start+24] == bytes(24) and obj[headers[names][4]] == 0, "ELF zero")
    stats["slots"] = stats["primary"] = length//24
    stats["symbol_bytes"] = length

    def string(k, offset):
        s = headers[k]
        require(s[1] == 3 and 0 < offset < s[5], offset)
        a = s[4]+offset
        if obj[a-1] and k == names and off:
            stats["suffixes"] += 1
        return obj[a:obj.index(b"\0", a, s[4]+s[5])]

    for i in range(length//24):
        pos = start+24*i
        off, info, vis, sec, value, size = unpack_from("<IBBHQQ", obj, pos)
        bind, kind = divmod(info, 16)
        require((i < local) == (bind == 0) and (sec < count or sec == 65521), i)
        if i == 0:
            word = b"<null>"
        elif off:
            word = string(names, off)
        else:
            require(info == 3 and 0 < sec < count, i)
            word = string(shstr, headers[sec][0])
            stats["section_names"] += 1
        require(0 < len(word) <= 4096 and min(word) >= 32 and max(word) <= 126, i)
        yield b"%08x\t.elfsym %08x %08x %s %s %s %04x %016x %016x\t# %s\n" % (
            pos, i, off, BIND[bind], KIND[kind], VIS[vis], sec, value, size, word)


def symbols(obj, text, previous=None):
    is_elf = obj.startswith(b"\x7fELF")
    header = b" ELF\n" if is_elf else b" COFF\n"
    require(text.startswith(b".typed64"+header), "typed header")
    related = b".reloc64"+text[8:]
    stats = verify(obj, related)
    if previous is not None:
        require(previous.startswith(b".reloc64"+header), "previous header")
        for a, b in zip(code_blocks(previous), code_blocks(text), strict=True):
            require(a == b, "code or fixup changed")
    cursor = 0
    lines = 0
    for line in (elf if is_elf else coff)(obj, stats):
        if not cursor:
            cursor = text.index(line)
        require(text.startswith(line, cursor), (cursor, line[:96], text[cursor:cursor+96]))
        cursor += len(line)
        lines += 1
    require(stats["primary"]+stats["auxiliary"] == stats["slots"], "slot count")
    require(text.count(b"\t.coffsym ")+text.count(b"\t.elfsym ") == stats["primary"] and
            text.count(b"\t.aux")+stats["primary"] == lines, "symbol row count")
    stats["symbol_lines"] = lines
    return stats


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("object", type=Path)
    ap.add_argument("source", type=Path)
    ap.add_argument("--previous", type=Path, help="optional original .reloc64 listing")
    a = ap.parse_args()
    obj, text = a.object.read_bytes(), a.source.read_bytes()
    stats = symbols(obj, text, a.previous.read_bytes() if a.previous else None)
    print(json.dumps(dict(stats, object_sha256=sha256(obj).hexdigest(),
                          source_sha256=sha256(text).hexdigest()), sort_keys=True))
