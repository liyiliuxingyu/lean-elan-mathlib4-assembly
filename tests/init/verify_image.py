#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Resolve every new initializer independently and match it to final image bytes."""
from collections import Counter, defaultdict
from hashlib import sha256
import argparse
import csv
import json
from pathlib import Path
import re
from struct import iter_unpack, pack_into, unpack_from


def require(truth, detail):
    if not truth:
        raise ValueError(detail)


def digest(b):
    return sha256(b).hexdigest()


def chunks(b):
    i=0
    while i<len(b):
        n=unpack_from("<I",b,i)[0]
        i+=4
        require(0<n<=len(b)-i,"payload length")
        yield b[i:i+n]
        i+=n


def resolve_map(path,elf):
    sections=defaultdict(dict)
    labels={}
    retired=b"__retired_leanasm_"
    pattern=re.compile(rb"\bI([0-9]{5})\.o\)?:\((\.[a-z]+)\)$")
    positions=(0,2,4) if elf else (0,1,3)
    extra={b"lean_inc_heartbeat",b"lean_alloc_object",b"lean_dec_ref_cold",b"lean_initialize",b"lean_initialize_runtime_module"}
    with path.open("rb") as f:
        for line in f:
            require(retired not in line,"retired symbol retained")
            if b".o" in line and b":(" in line:
                m=pattern.search(line.rstrip())
                if m:
                    row=line.split(None,positions[2])
                    k=int(m[1])
                    name=m[2]
                    require(name not in sections[k],(k,name))
                    sections[k][name]=(int(row[0],16),int(row[positions[1]],16))
            if b"initialize_" not in line and b" lean_" not in line:
                continue
            row=line.split(None,positions[2])
            if len(row)<=positions[2]:
                continue
            key=row[-1].strip()
            if not (key.startswith((b"initialize_",b"runtime_initialize_",b"meta_initialize_")) or key in extra):
                continue
            if not re.fullmatch(rb"[0-9A-Za-z_]+",key):
                continue
            addr=int(row[0],16)
            require(labels.setdefault(key,addr)==addr,("ambiguous",key,labels[key],addr))
    return sections,labels


def image(data,elf):
    ranges=[]
    pdata={}
    if elf:
        require(data[:6]==b"\x7fELF\x02\x01" and unpack_from("<HH",data,16)==(3,62),"ELF PIE")
        at=unpack_from("<Q",data,32)[0]
        step,count=unpack_from("<HH",data,54)
        for i in range(count):
            kind,flags,start,base,_,length=unpack_from("<IIQQQQ",data,at+step*i)
            if kind==1:
                ranges.append((base,base+length,start,flags&3))
    else:
        at=unpack_from("<I",data,60)[0]
        magic,machine,count=unpack_from("<4sHH",data,at)
        require((magic,machine)==(b"PE\0\0",0x8664),"PE32+")
        size=unpack_from("<H",data,at+20)[0]
        require(unpack_from("<H",data,at+24)[0]==0x20b,"AMD64")
        for i in range(count):
            off=at+24+size+40*i
            name,virt,base,length,start=unpack_from("<8sIIII",data,off)
            flags=unpack_from("<I",data,off+36)[0]
            mode=(1 if flags&0x20000000 else 0)|(2 if flags&0x80000000 else 0)
            ranges.append((base,base+min(length,virt),start,mode))
    def get(addr,n,mode):
        for first,end,start,attrs in ranges:
            if first<=addr and addr+n<=end and mode==attrs:
                pos=addr-first+start
                require(len(data)>=pos+n,"file bounds")
                return data[pos:pos+n]
        raise ValueError(("unmapped",hex(addr),n,mode))
    if not elf:
        base,length=unpack_from("<II",data,at+24+112+3*8)
        for a,b,x in iter_unpack("<III",get(base,length,0)):
            require(a not in pdata,("unwind conflict",a))
            pdata[a]=(b,x)
    return get,pdata


def recover(blob,elf):
    if elf:
        def span(i):
            start,size=unpack_from("<QQ",blob,64+64*i+24)
            return blob[start:start+size]
        code,strings=bytearray(span(1)),span(5)
        ids=[r[0] for r in iter_unpack("<IBBHQQ",span(4))]
        fixes=[]
        for i,kind,k,addend in iter_unpack("<QIIq",span(3)):
            require(addend==-4 and kind==(2 if k==1 else 4),"ELF fixup")
            fixes.append((i,k))
        fn=2
    else:
        base,count=unpack_from("<II",blob,8)
        size,start,rel=unpack_from("<III",blob,36)
        code=bytearray(blob[start:start+size])
        strings=blob[base+18*count:]
        ids=[unpack_from("<I",blob,base+18*i+4)[0] for i in range(count)]
        fixes=[]
        for i,k,kind in iter_unpack("<IIH",blob[rel:base]):
            require(kind==4,"COFF fixup")
            fixes.append((i,k))
        fn=0
    def name(k):
        off=ids[k]
        return strings[off:strings.index(0,off)]
    return name(fn),code,[(pos,None if k==1 else name(k))for pos,k in fixes]


def verify(exe,layout,inputs,objects,elf=False):
    sections,labels=resolve_map(layout,elf)
    data=exe.read_bytes()
    get,pdata=image(data,elf)
    stats=Counter()
    target=set()
    guards=set()
    successful=[]
    fmt="elf" if elf else "coff"
    blob=(objects/"Results.json").read_bytes()
    require(digest(blob)=="ed22effbeced7939f697cd8bcfb7a16f621016b81d8e57e4b41a42ecefedee37","objects")
    hashes=json.loads(blob)["hashes"]
    require(digest((inputs/"Init.tsv").read_bytes())=="92eecb7fd741ce647fba660b7df9b0e7b7a0a640e803db921ed2240d49eb8700","inventory")
    with (inputs/"Init.tsv").open(newline="",encoding="ascii")as f:
        table=list(csv.DictReader(f,delimiter="\t"))
    j=0
    for block in range(68):
        key=f"{fmt}{block:03d}.obj"
        raw=(objects/key).read_bytes()
        require(digest(raw)==hashes[key],key)
        for blob in chunks(raw):
            i=j
            j+=1
            if i not in sections:
                continue
            sec=sections[i]
            name,code,fixes=recover(blob,elf)
            addr,length=sec[b".text"]
            guard,n=sec[b".data"]
            require(n==1 and get(guard,n,2)==b"\0" and guard not in guards,("guard",i))
            guards.add(guard)
            require(name==table[i]["name"].encode() and labels[name]==addr and length==len(code),("name",i))
            require(sum(symbol is None for _,symbol in fixes)==1,("guard count",i))
            for pos,symbol in fixes:
                dest=guard if symbol is None else labels[symbol]
                if symbol is not None:
                    target.add(symbol)
                require(code[pos:pos+4]==bytes(4),("placeholder",i))
                pack_into("<i",code,pos,dest-(addr+pos+4))
            actual=get(addr,length,1)
            require(actual==code,("linked code mismatch",i,name))
            if not elf:
                unwind,size=sec[b".xdata"]
                require(size==8 and get(unwind,8,0)==blob[184:192],("unwind",i))
                require(pdata[addr]==(addr+length,unwind),("function bounds",i))
                stats["unwind"]+=1
            stats["functions"]+=1
            stats["code_bytes"]+=length
            stats["text_relocations"]+=len(fixes)
            successful.append((i,name.decode(),addr,guard))
    require(j==len(table)==33860 and len(guards)==len(sections)>0,"cardinality")
    stats["targets"]=len(target)
    stats["guards"]=len(guards)
    return dict(sha256=digest(data),counts=dict(stats),image=fmt),successful


def save(path,data):
    with path.open("xb") as f:
        f.write(data)


def listing(exe,layout,inputs,objects,out,elf=False,graph=None):
    result,table=verify(exe,layout,inputs,objects,elf)
    names={s for _,s,_,_ in table}
    if graph:
        visit=(graph/"Visit.txt").read_bytes()
        calls=(graph/"Calls.txt").read_bytes()
        require(digest(visit)=="e12f8e198dc77fa882cedc674d2bc31692bee2c5d4020cc7434b5d2cbfdedc66","visit trace")
        require(digest(calls)=="ed366e66a3582fda1b42cee854177bb18e06735bc5a53d506bfb64ff4cdb59c1","external trace")
        visited=set(visit.decode().splitlines())
        external=set(calls.decode().splitlines())
        require(len(visited)==32448 and visited<=names and len(names)==33402,"closure")
        require(len(external)==2178 and not names.intersection(external),"dependency names")
        # recover() checked that every referenced target is present. Also check
        # every destination used by the earlier controlled graph by name.
        _,labels=resolve_map(layout,elf)
        require({n.encode()for n in external}<=labels.keys(),"missing dependency")
        result.update(graph=len(visited),additional=len(names-visited),external=len(external))
    out.mkdir(parents=True)
    save(out/"Results.json",(json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
    save(out/"Verified.tsv","".join(f"{i}\t{n}\t{a}\t{g}\n"for i,n,a,g in table).encode())
    print("PASS",result)


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    for k in ["exe","layout","inputs","objects","out"]:
        a.add_argument(k,type=Path)
    a.add_argument("--graph",type=Path)
    a.add_argument("--elf",action="store_true")
    listing(**vars(a.parse_args()))
