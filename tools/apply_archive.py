#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Retarget the stage 166 library to the exact lean-c-apply object files."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from struct import iter_unpack, pack, pack_into, unpack_from
from init_archive import require, pinned, digest, members, symbols, frames, save, write, strings, HIDDEN

BASE = {
    "coff": "06e51d9fc82062d8725c8f164fba2a330b9125531a95893cd10cf4c346b5600a",
    "elf": "fbb3e50ebaab0635f59959d8ba0deb3f4ae38be4930b52939a3fb37e3b349986",
}
INDEX = "673be0b276dfc7faac57c2f6fffd7f4a7e8927c4cf5bd0e51682e3c7726a0b41"
RESULTS = "4e851c8c47071885a9c890f0bcd7a24402e5a93a248b0bdb4f048ab9c5de17b6"


def replacements(fmt, index, objects):
    rows = pinned(index, INDEX).splitlines()[1:]
    pins = json.loads(pinned(objects/"Results.json", RESULTS))["hashes"]
    parts = []
    for block in range(19):
        k = f"{fmt}{block:03d}.obj"
        for b in frames(pinned(objects/k, pins[k])):
            idx = len(parts)
            r = rows[idx].split(b"\t")
            require(int(r[0]) == idx, idx)
            parts.append((r[3],b))
    require(len(parts)==len(rows)==len(set(k for k,b in parts))==9663, "missing function")
    return parts


def coff(data, selection, counts):
    # The old COMDAT leader must keep its section and unwind associations.
    # Rename it, append an undefined symbol bearing its former name, and
    # retarget references in all other live code and data sections.
    machine,count,_,tab,n,extra,_ = unpack_from("<HHIIIHH", data)
    require(machine==0x8664 and extra==0,"COFF header")
    st = tab+18*n
    require(st+unpack_from("<I",data,st)[0]==len(data),"COFF strings")
    def name(b):
        return strings(data,st+unpack_from("<I",b,4)[0]) if b[:4]==bytes(4) else b.rstrip(b"\0")
    def section(b):
        return strings(data,st+int(b[1:].rstrip(b"\0"))) if b.startswith(b"/") else b.rstrip(b"\0")
    sections = {i+1:unpack_from("<8sIIIIIIHHI",data,20+40*i) for i in range(count)}
    out = bytearray(data)
    extension = bytearray()
    ids, old, locals_ = {}, set(), {}
    i = 0
    while i < n:
        pos = tab+i*18
        nm,at,k,kind,cl,aux = unpack_from("<8sIhHBB",data,pos)
        if cl==2 and k>0:
            s = name(nm)
            if s in selection:
                require(at==aux==0 and kind==32 and section(sections[k][0])==b".text$"+s, (s,k,kind))
                old.add(k)
                ids[i] = n+len(ids)
                pack_into("<II",out,pos,0,len(out)-st)
                out.extend(HIDDEN+s+b"\0")
                extension.extend(pack("<8sIhHBB",nm,0,0,kind,2,0))
        elif cl==3 and k>0:
            locals_[i] = k
        i += 1+aux
    require(i==n and len(ids)==len(selection)==len(old),"COFF symbol inventory")
    for k,(raw,_,_,_,_,off,_,num,_,flags) in sections.items():
        if not num or k in old:
            continue
        sec = section(raw)
        if sec.startswith((b".pdata",b".xdata")):
            continue
        if num==65535:
            require(flags&0x01000000,"COFF extended count")
            num = unpack_from("<I",data,off)[0]-1
            off += 10
        for j,(_,idx,typ) in enumerate(iter_unpack("<IIH",memoryview(data)[off:off+num*10])):
            require(locals_.get(idx) not in old,("COFF section reference",sec,idx,typ))
            if idx in ids:
                pack_into("<I",out,off+10*j+4,ids[idx])
                counts[str(typ)] += 1
    pack_into("<I",out,12,n+len(ids))
    pack_into("<I",out,st,len(out)-st)
    out[st:st] = extension
    return out


def elf(data, selection, counts):
    # Leave each existing section and the section-relative unwind entries
    # untouched. Only live function references change symbol index.
    at, = unpack_from("<Q",data,40)
    step,n,ns = unpack_from("<HHH",data,58)
    require(data[:6]==b"\x7fELF\x02\x01" and step==64 and n,"ELF header")
    sec = [unpack_from("<IIQQQQIIQQ",data,at+64*i) for i in range(n)]
    [si] = [i for i,s in enumerate(sec) if s[1]==2]
    sy = sec[si]
    st = sec[sy[6]]
    require(st[1]==3 and st[2]==0 and st[8]==1 and sy[9]==24,"ELF tables")
    def section(k):
        return strings(data,sec[ns][4]+sec[k][0])
    out = bytearray(data)
    base = len(out)
    out.extend(data[st[4]:st[4]+st[5]])
    tab = bytearray(data[sy[4]:sy[4]+sy[5]])
    ids, old, locals_ = {}, set(), {}
    for i,pos in enumerate(range(0,sy[5],24)):
        nm,info,other,k,val,size = unpack_from("<IBBHQQ",tab,pos)
        if info==18 and k:
            s = strings(data,st[4]+nm)
            if s in selection:
                require(section(k)==b".text."+s and val==0,(k,s,val))
                ids[i] = len(tab)//24
                old.add(k)
                pack_into("<I",tab,pos,len(out)-base)
                out.extend(HIDDEN+s+b"\0")
                tab.extend(pack("<IBBHQQ",nm,18,0,0,0,0))
        elif info<16 and k:
            locals_[i] = k
    require(len(ids)==len(old)==len(selection),"ELF symbol inventory")
    for s in sec:
        if s[1]!=4 or s[7] in old:
            continue
        require(s[6]==si and s[9]==24, "ELF relocation table")
        src = section(s[7])
        if src in (b".eh_frame",b".debug_frame"):
            continue
        for j,(_,typ,idx,_) in enumerate(iter_unpack("<QIIq",memoryview(data)[s[4]:s[4]+s[5]])):
            require(locals_.get(idx) not in old,("ELF section reference",src,idx,typ))
            if idx in ids:
                pack_into("<I",out,s[4]+24*j+12,ids[idx])
                counts[str(typ)] += 1
    pack_into("<QQ",out,at+64*sy[6]+24,base,len(out)-base)
    out.extend(bytes(-len(out)%8))
    pack_into("<QQ",out,at+64*si+24,len(out),len(tab))
    out.extend(tab)
    return out


def build(fmt,original,index,objects,out,external=False):
    require(digest(original)==BASE[fmt],"wrong stage 166 archive")
    parts = replacements(fmt,index,objects)
    selected = {k for k,b in parts}
    stream = members(original)
    first,name,table = next(stream)
    require(first==8 and not name,"archive index")
    by_member = defaultdict(set)
    count = 0
    blocked = {HIDDEN+k for k in selected}
    for k,ref in symbols(table):
        require(k not in blocked,"retired name already present")
        count += 1
        if k in selected:
            by_member[ref].add(k)
    require(sum(map(len,by_member.values()))==len(parts) and len(by_member)==2590,"definitions")
    if external:
        names = b"".join(k+b"\0" for k,ref in symbols(table) if k not in selected)
        table_out = bytearray(pack(">I",count-len(parts))+bytes((count-len(parts))*4)+names)
    else:
        table_out = bytearray(table)
    out.mkdir(parents=True)
    dest = out/("LeanFiltered.a" if external else "libLeanAsm.a")
    redirect = coff if fmt=="coff" else elf
    counts = Counter()
    new, retained = {}, {}
    with dest.open("xb") as f:
        f.write(b"!<arch>\n")
        write(f,b"",table_out)
        begin = f.tell()
        if not external:
            for i,(name,b) in enumerate(parts):
                new[name] = f.tell()
                write(f,f"A{i:05d}.o".encode(),b)
        for offset,member,b in stream:
            if offset in by_member:
                require(member.startswith(b"m"),member)
                b = redirect(b,by_member[offset],counts)
            retained[offset] = f.tell()
            write(f,member,b)
        require(len(retained)==45969 and set(by_member)<=retained.keys(),"members")
        i = 0
        for name,offset in symbols(table):
            if not external or name not in selected:
                pack_into(">I",table_out,4+4*i,new.get(name,retained[offset]))
                i += 1
        require(i==count-(len(parts) if external else 0),"symbol count")
        f.seek(8)
        write(f,b"",table_out)
        require(f.tell()==begin,"archive header size")
    stream = members(dest)
    require(next(stream)==(8,b"",table_out),"readback")
    expected = ((k,new.get(k,retained[o])) for k,o in symbols(table) if not external or k not in selected)
    for old, current in zip(expected,symbols(table_out),strict=True):
        require(old==current,old)
    if not external:
        for i,(name,b) in enumerate(parts):
            require(next(stream)==(new[name],f"A{i:05d}.o".encode(),b),i)
    require(sum(1 for _ in stream)==len(retained),"archive length")
    report = dict(format=fmt, external=external, before=BASE[fmt], after=digest(dest),
                  size=dest.stat().st_size, originals=len(retained), inserted=len(new),
                  retired=len(parts), modules=len(by_member), symbols=count-(len(parts) if external else 0),
                  relocated=dict(counts), total_relocations=sum(counts.values()))
    save(out/"Index.json",(json.dumps(report,sort_keys=True,indent=2)+"\n").encode())
    print("PASS",report)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fmt",choices=["coff","elf"])
    for k in ("original","index","objects","out"):
        p.add_argument(k,type=Path)
    p.add_argument("--external",action="store_true")
    build(**vars(p.parse_args()))
