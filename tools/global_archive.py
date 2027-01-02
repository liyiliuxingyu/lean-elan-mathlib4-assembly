#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Integrate canonical global accessor objects while preserving each module's storage."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from struct import pack, pack_into, unpack_from
from init_archive import require, pinned, digest, members, symbols, frames, save, write, strings, HIDDEN
import apply_archive

PREFIX = b"__leanasm_cell_"
BASE = {
    "coff": "2a67c9058e5508722a0fbe37e386077db41e467e32eec1ed3fcbb5a115da1bee",
    "elf": "73bc57cd17deb196c975f79d932d9af2f411e6a1b4199ad7e4abcc48322b29c5"
}
INDEX = "874e987208e2ebdc9dcfec73901f153963ca7492b73b0553a50ba3245fb36deb"
RESULTS = "423eef3e196317a106f9fb3e86430bb565a5c5d991daaf515cec9979eb62e838"


def read_parts(fmt, index, objects):
    rows = pinned(index, INDEX).splitlines()[1:]
    hashes = json.loads(pinned(objects/"Results.json", RESULTS))["hashes"]
    parts = []
    for n in range(30):
        name = f"{fmt}{n:03d}.obj"
        for blob in frames(pinned(objects/name, hashes[name])):
            i = len(parts)
            row = rows[i].split(b"\t")
            require(i == int(row[0]), i)
            parts.append((row[3], row[4], row[5], blob))
    require(len(parts) == len(rows) == len(set(x[0] for x in parts)) == 15011, "inventory")
    return parts


def alias_coff(data, wanted):
    # The section number and value are inherited from the original local.
    # The original static symbols and their relocation indices remain valid.
    tab, count = unpack_from("<II", data, 8)
    start = tab+18*count
    require(start+unpack_from("<I", data, start)[0] == len(data), "COFF string table")
    extra, found = bytearray(), set()
    i = 0
    while i < count:
        raw, val, k, kind, cl, aux = unpack_from("<8sIhHBB", data, tab+i*18)
        i += 1+aux
        if cl != 3 or k <= 0 or aux:
            continue
        nm = strings(data, start+unpack_from("<I", raw, 4)[0]) if raw[:4] == bytes(4) else raw.rstrip(b"\0")
        nm = bytes(nm)
        if nm not in wanted:
            continue
        require(nm not in found and kind == (32 if wanted[nm] else 0) and val == 0, nm)
        found.add(nm)
        extra.extend(pack("<IIIhHBB", 0, len(data)-start, val, k, kind, 2, 0))
        data.extend(PREFIX+nm+b"\0")
    require(i == count and found == wanted.keys(), ("COFF private symbols", len(found), len(wanted)))
    pack_into("<I", data, 12, count+len(found))
    pack_into("<I", data, start, len(data)-start)
    data[start:start] = extra
    return data


def alias_elf(data, wanted):
    # Keep all original local symbols and indices. Append an STV_HIDDEN
    # global alias in the same section at the same address, with its size.
    at, = unpack_from("<Q", data, 40)
    count, = unpack_from("<H", data, 60)
    sec = [unpack_from("<IIQQQQIIQQ", data, at+64*i) for i in range(count)]
    [si] = [i for i, item in enumerate(sec) if item[1] == 2]
    sy = sec[si]
    st = sec[sy[6]]
    require(sy[4]+sy[5] == len(data) and st[4]+st[5] <= sy[4] and sy[9] == 24, "ELF tables")
    out = data[:st[4]+st[5]]
    table = data[sy[4]:]
    found = set()
    for i in range(0, sy[5], 24):
        off, info, other, k, val, size = unpack_from("<IBBHQQ", table, i)
        if not off or not k or info not in (1, 2):
            continue
        nm = strings(data, st[4]+off)
        nm = bytes(nm)
        if nm not in wanted:
            continue
        require(nm not in found and info == (2 if wanted[nm] else 1) and val == 0, nm)
        found.add(nm)
        table.extend(pack("<IBBHQQ", len(out)-st[4], info+16, 2, k, val, size))
        out.extend(PREFIX+nm+b"\0")
    require(found == wanted.keys(), ("ELF private symbols", len(found), len(wanted)))
    pack_into("<Q", out, at+64*sy[6]+32, len(out)-st[4])
    out.extend(bytes(-len(out)%8))
    pack_into("<QQ", out, at+64*si+24, len(out), len(table))
    out.extend(table)
    return out


def plan(table, parts):
    selected = {k for k, _, _, _ in parts}
    blocked = {HIDDEN+k for k in selected}
    exported = set()
    by_member = defaultdict(set)
    owner = {}
    for name, offset in symbols(table):
        require(name not in blocked and not name.startswith(PREFIX), "reserved name")
        exported.add(name)
        if name in selected:
            require(name not in owner, name)
            owner[name] = offset
            by_member[offset].add(name)
    require(selected == owner.keys() and len(by_member) == 2093, "source modules")
    private = defaultdict(dict)
    public = set()
    aliases = {}
    for k, kind, x, _ in parts:
        if kind == b"load":
            require(x in exported and x not in selected, x)
            public.add(x)
            continue
        offset = owner[k]
        needed = {
            b"value": [(x+b"_value", False)],
            b"once": [(x, False), (x+b"_once", False), (b"_init_"+x, True)]
        }[kind]
        for name, is_function in needed:
            require(aliases.setdefault(PREFIX+name, offset) == offset, "alias reused in another module")
            require(private[offset].setdefault(name, is_function) == is_function, name)
    require(len(aliases) == 19523 and len(public) == 29, "global inventory")
    return by_member, private, aliases, public


def build(fmt, original, index, objects, out):
    require(digest(original) == BASE[fmt], "stage 169 baseline")
    parts = read_parts(fmt, index, objects)
    stream = members(original)
    off, name, table = next(stream)
    require(off == 8 and not name, "archive header")
    by_member, private, aliases, public = plan(table, parts)
    old_count, = unpack_from(">I", table)
    count = old_count+len(aliases)
    # Keep exact symbol order, then append the aliases in deterministic order.
    t = bytearray(pack(">I", count)+bytes(4*count))
    for k, _ in symbols(table):
        t.extend(k+b"\0")
    for k in sorted(aliases):
        t.extend(k+b"\0")
    if len(t) % 2:
        t.append(0)
    redirect, alias = (apply_archive.coff, alias_coff) if fmt == "coff" else (apply_archive.elf, alias_elf)
    out.mkdir(parents=True)
    dest = out/"libLeanAsm.a"
    new, retained, counts = {}, {}, Counter()
    with dest.open("xb") as f:
        f.write(b"!<arch>\n")
        write(f, b"", t)
        start = f.tell()
        for i, (fn, _, _, blob) in enumerate(parts):
            new[fn] = f.tell()
            write(f, f"G{i:05d}.o".encode(), blob)
        for old, member, b in stream:
            if old in by_member:
                require(member.startswith(b"m"), member)
                b = redirect(b, by_member[old], counts)
                b = alias(b, private[old])
            retained[old] = f.tell()
            write(f, member, b)
        require(len(retained) == 55632 and by_member.keys() <= retained.keys(), "input members")
        for i, (k, ref) in enumerate(symbols(table)):
            pack_into(">I", t, 4+4*i, new.get(k, retained[ref]))
        require(i+1 == old_count, "input symbol count")
        for j, k in enumerate(sorted(aliases)):
            pack_into(">I", t, 4+4*(j+old_count), retained[aliases[k]])
        f.seek(8)
        write(f, b"", t)
        require(f.tell() == start, "archive offsets")
    stream = members(dest)
    require(next(stream) == (8, b"", t), "readback")
    actual = symbols(t)
    for k, ref in symbols(table):
        require(next(actual) == (k, new.get(k, retained[ref])), k)
    for name, ref in sorted(aliases.items()):
        require(next(actual) == (name, retained[ref]), name)
    require(next(actual, None) is None, "symbol table tail")
    for i, (fn, _, _, blob) in enumerate(parts):
        require(next(stream) == (new[fn], f"G{i:05d}.o".encode(), blob), i)
    require(sum(1 for _ in stream) == len(retained), "archive length")
    report = dict(format=fmt, before=BASE[fmt], after=digest(dest), size=dest.stat().st_size,
                  originals=len(retained), inserted=len(new), retired=len(new), aliases=len(aliases),
                  public_targets=len(public), modules=len(by_member), symbols=count, relocated=dict(counts),
                  total_relocations=sum(counts.values()))
    save(out/"Index.json", (json.dumps(report, sort_keys=True, indent=2)+"\n").encode())
    print("PASS", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fmt", choices=("coff", "elf"))
    for k in ("original", "index", "objects", "out"):
        p.add_argument(k, type=Path)
    build(**vars(p.parse_args()))
