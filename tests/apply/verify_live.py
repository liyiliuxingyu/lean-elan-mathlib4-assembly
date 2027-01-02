#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Prove which entry points the real runtime driver invoked, including PIE/PE addresses."""
import argparse
from collections import Counter
import json
from pathlib import Path
from struct import iter_unpack, unpack_from, pack_into
import sys
from groups_apply import groups, require, digest, save, TOTAL
from verify_apply import check, recipe
sys.path.append(str(Path(__file__).resolve().parents[1]/"init"))
from verify_image import image


def labels(path, wanted, elf):
    field = 4 if elf else 3
    found = {}
    with path.open("rb") as f:
        for line in f:
            require(b"__retired_leanasm_" not in line, ("old definition in executable",line[:160]))
            words = line.split(None,field)
            if len(words) <= field:
                continue
            name = words[-1].strip()
            if name in wanted:
                address = int(words[0],16)
                require(found.setdefault(name,address)==address, ("ambiguous label",name))
    require(wanted<=found.keys(),("missing",sorted(wanted-found.keys())[:5]))
    return found


def table(data, addr, get, elf):
    if not elf:
        head = unpack_from("<I",data,60)[0]
        base = unpack_from("<Q",data,head+24+24)[0]
        return [p-base for p, in iter_unpack("<Q",get(addr,8*TOTAL,2))]
    sh = unpack_from("<Q",data,40)[0]
    n = unpack_from("<H",data,60)[0]
    require(len(get(addr,8*TOTAL,2))==8*TOTAL, "PIE table")
    entries = [None]*TOTAL
    for i in range(n):
        s = sh+64*i
        if unpack_from("<I",data,s+4)[0]!=4:
            continue
        start,length = unpack_from("<QQ",data,s+24)
        for r,kind,symbol,addend in iter_unpack("<QIIq",memoryview(data)[start:start+length]):
            if addr<=r<addr+8*TOTAL:
                j = (r-addr)//8
                require(entries[j] is None and (r%8,kind,symbol)==(0,8,0),("PIE relocation",r))
                entries[j] = addend
    require(None not in entries, "missing PIE entry")
    return entries


def verify(exe, layout, inputs, objects, out, elf=False, *, reader=None):
    data = exe.read_bytes()
    rows = [item for _,chunk in groups(inputs,objects,elf) for item in chunk]
    wanted = {p[0].encode() for _,p,c,b,a in rows}
    targets = {name.encode() for _,p,c,b,a in rows for _,name in recipe(p,elf)[1]}
    require(len(wanted)==TOTAL, "duplicate")
    symbols = wanted|targets|{b"probes"}
    if reader:
        get,pdata,loc,entries = reader(data,layout,symbols,elf)
    else:
        get,pdata = image(data,elf)
        loc = labels(layout,symbols,elf)
        entries = table(data,loc[b"probes"],get,elf)
    counts = Counter()
    listing = ["number\taddress\tlength\tcalls\tsha256\n"]
    ends = []
    for i,p,c,b,a in rows:
        check(p,elf,b,a)
        code,fixes = recipe(p,elf)
        buf = bytearray(code)
        addr = loc[p[0].encode()]
        require(addr==entries[i],("wrong dispatch address",i))
        for off,key in fixes:
            require(buf[off-1:off+4]==b"\xe8\0\0\0\0",("expected call",i,off))
            pack_into("<i",buf,off,loc[key.encode()]-(addr+off+4))
        require(get(addr,len(buf),1)==buf,("wrong function body",i))
        if not elf:
            end,x = pdata[addr]
            require(end==addr+len(buf) and get(x,8,0)==bytes.fromhex("0107020007014700"),("unwind",i))
            counts["unwind"]+=1
        ends.append((addr,addr+len(buf)))
        counts.update(functions=1,bytes=len(buf),calls=len(fixes))
        listing.append(f"{i}\t{addr:x}\t{len(buf)}\t{len(fixes)}\t{digest(buf)}\n")
    ends.sort()
    require(all(x[1]<=y[0] for x,y in zip(ends,ends[1:])), "overlapping bodies")
    out.mkdir(parents=True)
    report = dict(counts=counts, executable=digest(data), table=hex(loc[b"probes"]),
                  targets={s.decode():hex(loc[s]) for s in targets})
    save(out/"Verified.tsv","".join(listing).encode())
    save(out/"Results.json",(json.dumps(report,sort_keys=True,indent=2)+"\n").encode())
    print("PASS all live addresses",dict(counts),digest(data))


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for item in ["exe","layout","inputs","objects","out"]:
        p.add_argument(item,type=Path)
    p.add_argument("--elf",action="store_true")
    verify(**vars(p.parse_args()))
