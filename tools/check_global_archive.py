#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check exact archive members, symbol ownership, typed aliases and all redirected relocations."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from struct import iter_unpack, unpack_from
from check_apply_archive import blocks, first, entries
from init_archive import pinned, frames, strings, digest, save, require, HIDDEN
from global_archive import PREFIX, INDEX, RESULTS, BASE

PUBLISHED = {
    "coff": "225175a18c9724f9178c3aaf634392fbd7841fdabab732af9413ed97ae9c27c7",
    "elf": "037238cecb4648c49566090b507a3e28c908ba4b7e812b87b821c5fcd51503f0"
}


def coff(b):
    arch, count, _, table, n, extra, _ = unpack_from("<HHIIIHH",b)
    require(arch == 0x8664 and not extra, "COFF header")
    st = table+18*n
    require(st+unpack_from("<I", b, st)[0] == len(b), "COFF final size")
    syms, sec, rel = {}, [], {}
    i = 0
    while i < n:
        raw, val, k, typ, cl, aux = unpack_from("<8sIhHBB", b, table+i*18)
        name = raw.rstrip(b"\0") if raw[:4] != bytes(4) else strings(b,st+int.from_bytes(raw[4:],"little"))
        syms[i] = (name, k, val, typ, cl, aux)
        i += 1+aux
    require(i == n, "COFF auxiliaries")
    for i in range(count):
        data = unpack_from("<8sIIIIIIHHI", b, 20+i*40)
        name, _, _, size, off, pos, _, num, _, flags = data
        key = name.rstrip(b"\0")
        if key.startswith(b"/"):
            key = strings(b, st+int(key[1:]))
        # COFF BSS sections have a nonzero virtual size but no file payload.
        sec.append((key, data[1:], b[off:off+size] if off else b""))
        if num == 65535:
            require(flags & 0x01000000, "overflow indication")
            num = unpack_from("<I", b, pos)[0]-1
            pos += 10
        if num:
            rel[i+1] = [(at, typ, sym, 0) for at,sym,typ in
                        iter_unpack("<IIH",memoryview(b)[pos:pos+10*num])]
    return syms, sec, rel


def elf(b):
    start, = unpack_from("<Q", b, 40)
    step, n, ns = unpack_from("<HHH", b, 58)
    require(b[:6] == b"\x7fELF\x02\x01" and step == 64, "ELF header")
    sections = [unpack_from("<IIQQQQIIQQ", b, start+step*i) for i in range(n)]
    [sy] = [s for s in sections if s[1] == 2]
    st = sections[sy[6]]
    syms, sec, rel = {}, [], {}
    for i, (off,typ,other,k,val,size) in enumerate(iter_unpack("<IBBHQQ",memoryview(b)[sy[4]:sy[4]+sy[5]])):
        syms[i] = (strings(b,st[4]+off), k, val, typ & 15, typ >> 4, size, other)
    for j, s in enumerate(sections):
        name = strings(b, sections[ns][4]+s[0])
        payload = memoryview(b)[s[4]:s[4]+s[5]]
        if s[1] == 4:
            require(s[7] not in rel, "duplicate relocation section")
            rel[s[7]] = list(iter_unpack("<QIIq",payload))
        if s[1] in (2,3):
            info = s[1:4]+s[6:]
        else:
            info = s[1:]
        body = b"" if s[1] in (2,3,4,8) else bytes(payload)
        if j:
            sec.append((name, info, body))
    return syms, sec, rel


def check_module(fmt, before, after, chosen, desired, counts):
    parse = elf if fmt == "elf" else coff
    old, sec, rel = parse(before)
    new, ns, nr = parse(after)
    require(sec == ns and rel.keys() == nr.keys(), "changed sections")
    local, public = (0,1) if fmt == "elf" else (3,2)
    hidden = set()
    redirects = {}
    extra = {v[0]: (i,v) for i,v in new.items() if i not in old}
    require(len(extra) == len(new)-len(old) == len(chosen)+len(desired), "added names")
    found, replaced = set(), set()
    for i, s in old.items():
        name, k, val, kind, cl = s[:5]
        actual = new[i]
        if cl == public and name in chosen and k > 0:
            require(actual == (HIDDEN+name,)+s[1:] and not val, name)
            index, ref = extra[name]
            require(ref[1:5] == (0,0,kind,public) and not any(ref[5:]), name)
            require(k not in hidden, name)
            hidden.add(k)
            redirects[i] = index
            replaced.add(name)
        else:
            require(actual == s, name)
        if cl == local and k > 0 and name in desired:
            _, alias = extra[PREFIX+name]
            require(name not in found and alias[1:4] == s[1:4] and alias[4] == public, name)
            expected_kind = (2 if desired[name] else 1) if fmt == "elf" else (32 if desired[name] else 0)
            require(kind == expected_kind and not val, name)
            require(alias[5:] == ((s[5],2) if fmt == "elf" else (0,)), name)
            found.add(name)
            counts["callbacks" if desired[name] else "storage"] += 1
    require(found == desired.keys() and replaced == chosen, "module coverage")
    for k, entries_before in rel.items():
        label = sec[k-1][0]
        keep = k in hidden or label.startswith((b".pdata",b".xdata")) or label in (b".eh_frame",b".debug_frame")
        for item, active in zip(entries_before, nr[k], strict=True):
            at, typ, idx, add = item
            expected = idx if keep else redirects.get(idx,idx)
            require(active == (at,typ,expected,add), (label, at, idx, expected))
            if idx != expected:
                counts["redirected"] += 1
            else:
                counts["preserved"] += 1


def verify(fmt, original, archive, index, objects, out):
    require(digest(original) == BASE[fmt] and digest(archive) == PUBLISHED[fmt], "library digests")
    lines = pinned(index,INDEX).splitlines()[1:]
    hashes = json.loads(pinned(objects/"Results.json",RESULTS))["hashes"]
    ref, actual = blocks(original), blocks(archive)
    t0, t1 = first(ref), first(actual)
    targets, desired, owners = {}, defaultdict(dict), {}
    labels = {}
    new_members = sha256()
    for n in range(30):
        key = f"{fmt}{n:03d}.obj"
        for b in frames(pinned(objects/key, hashes[key])):
            i = len(targets)
            row = lines[i].split(b"\t")
            name, kind, x = row[3:6]
            offset, tag, blob = next(actual)
            require(int(row[0]) == i and tag == f"G{i:05d}.o".encode() and blob == b, i)
            targets[name] = offset
            new_members.update(sha256(blob).digest())
            if kind == b"value":
                labels[name] = [(x+b"_value",False)]
            elif kind == b"once":
                labels[name] = [(x,False),(x+b"_once",False),(b"_init_"+x,True)]
            else:
                require(kind == b"load", name)
                labels[name] = []
    by_member = defaultdict(set)
    for name, pos in entries(t0):
        if name not in targets:
            continue
        by_member[pos].add(name)
        for symbol, is_fn in labels[name]:
            require(owners.setdefault(PREFIX+symbol,pos) == pos, symbol)
            desired[pos][symbol] = is_fn
    require(len(by_member) == 2093 and len(targets) == len(lines) == 15011, "coverage")
    moved, counts = {}, Counter()
    for before, after in zip(ref, actual, strict=True):
        oldpos, oldtag, x = before
        pos, tag, y = after
        require(oldtag == tag and oldpos not in moved, tag)
        moved[oldpos] = pos
        if oldpos in by_member:
            check_module(fmt,x,y,by_member[oldpos],desired[oldpos],counts)
            counts["modules"] += 1
        else:
            require(x == y, tag)
            counts["unaltered"] += 1
    names = entries(t1)
    for name, pos in entries(t0):
        require(next(names) == (name, targets.get(name,moved[pos])), name)
        counts["original_symbols"] += 1
    for label,pos in sorted(owners.items()):
        require(next(names) == (label,moved[pos]), label)
    require(next(names,None) is None and len(owners) == 19523, "alias index")
    require((counts["modules"], counts["unaltered"], counts["callbacks"], counts["storage"], counts["redirected"])
            == (2093,53539,5226,14297,130), counts)
    result = dict(format=fmt, archive=PUBLISHED[fmt], base=BASE[fmt], size=archive.stat().st_size,
                  retained=len(moved), replaced=len(targets), aliases=len(owners), counts=dict(counts),
                  member_hash=new_members.hexdigest(), symbols=counts["original_symbols"]+len(owners))
    save(out,(json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    print("PASS",result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fmt", choices=("coff","elf"))
    for k in ("original","archive","index","objects","out"):
        p.add_argument(k,type=Path)
    verify(**vars(p.parse_args()))
