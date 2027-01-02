#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify shipped static ELF / Win64 executables against every input and GNU ld map."""
import argparse
import json
from pathlib import Path
from struct import unpack_from, iter_unpack, pack
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tests/apply"))
from verify_live import image, verify, require, TOTAL, digest, save
from live_apply import fixture, groups


def static_elf(data):
    require(data[:6]==b"\x7fELF\x02\x01" and unpack_from("<HH",data,16)==(2,62),
            "expected static x86-64 ET_EXEC")
    at=unpack_from("<Q",data,32)[0]
    size,count=unpack_from("<HH",data,54)
    require(size==56 and 1<=count<=128,"program headers")
    ranges=[]
    stack=False
    for i in range(count):
        tag,flags,off,va,_,n,mem=unpack_from("<IIQQQQQ",data,at+i*size)
        require(tag not in (2,3),"dynamic segment or interpreter")
        if tag==0x6474e551:
            require(flags==6,"executable stack")
            stack=True
        if tag==1:
            require(n<=mem and off+n<=len(data) and flags in (4,5,6),"segment")
            ranges.append((va,va+n,off,flags&3))
    require(stack,"missing GNU_STACK")
    def get(addr,length,mode):
        for low,high,start,flags in ranges:
            if low<=addr and addr+length<=high and mode==flags:
                return data[start+addr-low:start+addr-low+length]
        raise ValueError(("unmapped ELF address",hex(addr),length,mode))
    return get,{}


def unwind(get,addr,end,x):
    # Independent x64 unwinder for just the three encodings emitted
    # by these functions. Reconstruct all prologue bytes and offsets.
    version,size,count,frame=get(x,4,0)
    require(version==1 and frame==0 and end>=addr+size,("unwind header",addr))
    rec=get(x+4,count*2,0)
    pushes=[]
    i=0
    used=0
    while i<len(rec):
        offset,kind=rec[i:i+2]
        i+=2
        op,info=kind&15,kind>>4
        if op==0:
            require(info in (3,5,6,7,12,13,14,15),"pushed register")
            b=(b"\x41" if info>=8 else b"")+bytes([0x50+info%8])
            used+=8
        else:
            if op==1 and info==0:
                amount,=unpack_from("<H",rec,i)
                amount*=8
                i+=2
                b=b"\x48\x81\xec"+pack("<I",amount)
            else:
                require(op==2,"unexpected unwind code")
                amount=(info+1)*8
                b=b"\x48\x83\xec"+bytes([amount])
            used+=amount
        pushes.append((offset,b))
    actual=bytearray()
    for offset,b in reversed(pushes):
        actual.extend(b)
        require(offset==len(actual),"unwind code offset")
    require((not used or (used>=32 and used%16==8)) and len(actual)==size
            and get(addr,size,1)==actual,("unwind does not match prologue",hex(addr)))


def read_map(layout,base,wanted):
    loc,regions={},{}
    for line in layout.read_bytes().splitlines():
        w=line.split()
        if len(w)==4 and w[0]==b".text" and w[3] in (b"Runtime.o",b"Run.o"):
            name=w[-1]
            require(name not in regions,("duplicate text",name))
            start=int(w[1],16)-base
            regions[name]=(start,start+int(w[2],16))
        if len(w)!=2 or not w[0].startswith(b"0x"):
            continue
        name=w[1]
        if name not in wanted and not name.startswith((b"asm_",b"lean_")):
            continue
        rva=int(w[0],16)-base
        require(loc.setdefault(name,rva)==rva,("conflicting address",name))
    require(wanted<=loc.keys(),("missing symbols",sorted(wanted-loc.keys())[:5]))
    return loc,regions


def audit(exe,layout,inputs,objects,out,elf):
    records={}
    def standalone(data,layout,wanted,elf):
        base=0
        if elf:
            get,pdata=static_elf(data)
            entry=unpack_from("<Q",data,24)[0]
            start=b"_start"
        else:
            sys.path.insert(0,str(ROOT/"windows"))
            from audit import inspect
            kind,imports=inspect(data)
            require(kind=="console" and imports=={"kernel32.dll":{
                "VirtualAlloc","VirtualFree","ExitProcess","GetStdHandle",
                "GetCommandLineW","WriteFile"}},"unexpected imports")
            records["imports"]=sorted(imports["kernel32.dll"])
            get,pdata=image(data,False)
            opt=unpack_from("<I",data,60)[0]+24
            base=unpack_from("<Q",data,opt+24)[0]
            entry=unpack_from("<I",data,opt+16)[0]
            start=b"win_start"
        names=wanted|{start,b"specs",b"end_specs"}
        loc,regions=read_map(layout,base,names)
        require(loc[start]==entry,"entry point")
        api={b"lean_apply_"+str(n).encode() for n in range(1,17)}
        api.update(b"lean_apply_m lean_apply_n lean_alloc_ctor lean_alloc_closure lean_mark_mt lean_dec lean_dec_ref lean_dec_ref_cold lean_inc lean_inc_ref".split())
        require(api<=loc.keys(),"runtime API")
        seen=set()
        for part,num in ((b"Runtime.o",33),(b"Run.o",25)):
            lo,hi=regions[part]
            labels={n:v for n,v in loc.items() if lo<=v<hi}
            require(len(labels)==len(set(labels.values()))==num,(part,len(labels),num))
            if part==b"Runtime.o":
                require(api<=labels.keys(),"non-native runtime API")
            for k,a in labels.items():
                get(a,1,1)
                if not elf:
                    end,x=pdata[a]
                    require(a<end<=hi,"unwind outside object")
                    unwind(get,a,end,x)
                    seen.add(a)
            records[part.decode()]=dict(symbols=len(labels),size=hi-lo,sha256=digest(get(lo,hi-lo,1)))
        if not elf:
            require(len(pdata)==len(seen)+TOTAL,"unwind table size")
            end=0
            for a,(b,x) in pdata.items():
                require(end<=a<b,"unordered or overlapping unwind records")
                end=b
            records["unwind"]=len(pdata)
        entries=[v-base for (v,) in iter_unpack("<Q",get(loc[b"probes"],8*TOTAL,2))]
        require(len(set(entries))==TOTAL,"duplicate pointer")
        require(loc[b"probes"]+8*TOTAL==loc[b"specs"],"probe table size")
        expected=b"".join(fixture(i,p)[0] for _,rows in groups(inputs,None,elf) for i,p,*_ in rows)
        require(loc[b"end_specs"]-loc[b"specs"]==len(expected)
                and get(loc[b"specs"],len(expected),2)==expected,"linked fixture")
        records["fixture"]=digest(expected)
        return get,pdata,loc,entries
    verify(exe,layout,inputs,objects,out,elf,reader=standalone)
    save(out/"Native.json",(json.dumps(records,indent=2,sort_keys=True)+"\n").encode())
    print("PASS standalone",records)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ["exe","layout","inputs","objects","out"]:
        p.add_argument(k,type=Path)
    p.add_argument("--elf",action="store_true")
    audit(**vars(p.parse_args()))
