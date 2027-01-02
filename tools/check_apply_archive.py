#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify stage 169 against the split link, batch inventory and unmodified index."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
from apply_archive import replacements, BASE
from init_archive import digest, require, save

SPLIT = {
    "coff": "94611de0a04c522d0cec204c1a22d0137df4b0fdb4ba91d110799ba3919806f5",
    "elf": "8bb4541e6cfd8e037c5229e680dee1754a70994950232cbbf09528a7abc86381",
}


def blocks(path):
    with path.open("rb") as f:
        require(f.read(8)==b"!<arch>\n","archive signature")
        while header:=f.read(60):
            start=f.tell()-60
            tag=header[:16].rstrip(b" ")
            n=int(header[48:58])
            require(0<n<=100_000_000 and tag.endswith(b"/") and
                    header==tag.ljust(16)+b"0           0     0     644     "+
                    str(n).encode().ljust(10)+b"\x60\n", ("member header",path,start))
            data=f.read(n)
            require(len(data)==n and (n%2==0 or f.read(1)==b"\n"),("truncated",path,start))
            yield start,tag[:-1],data


def first(source):
    pos,name,table=next(source)
    require(pos==8 and name==b"","missing symbol table")
    return table


def entries(table):
    n=int.from_bytes(table[:4],"big")
    j=4+4*n
    require(n and j<len(table),"index bounds")
    for i in range(n):
        end=table.index(0,j)
        name=table[j:end]
        require(name and not name.startswith(b"__retired_leanasm_"),"private name exported")
        yield name,unpack_from(">I",table,4+4*i)[0]
        j=end+1
    require(table[j:] in (b"",b"\0"),"trailing index data")


def verify(fmt,original,filtered,archive,index,objects,out):
    require(digest(original)==BASE[fmt] and digest(filtered)==SPLIT[fmt],"input provenance")
    ref=blocks(original)
    left,right=blocks(filtered),blocks(archive)
    original_index,split_index,combined=map(first,(ref,left,right))
    ref.close()
    parts=replacements(fmt,index,objects)
    changed={}
    new=sha256()
    for i,(key,obj) in enumerate(parts):
        offset,name,data=next(right)
        require(name==f"A{i:05d}.o".encode() and obj==data,("replacement",i))
        changed[key]=offset
        new.update(sha256(data).digest())
    moved={}
    kept=sha256()
    for (before,n1,b1),(after,n2,b2) in zip(left,right,strict=True):
        require(n1==n2 and b1==b2 and n1.startswith((b"I",b"m")),("split object",n1,n2))
        moved[before]=after
        kept.update(sha256(b1).digest())
    require(len(moved)==45969,"incomplete archive")
    split=entries(split_index)
    original=entries(original_index)
    seen=set()
    names=sha256()
    count=0
    for name,at in entries(combined):
        require(next(original)[0]==name,("changed public symbol",name))
        names.update(name+b"\0")
        if name in changed:
            require(name not in seen and at==changed[name],("replacement offset",name))
            seen.add(name)
        else:
            key,prior=next(split)
            require(key==name and at==moved[prior],("split offset",name))
        count+=1
    require(next(original,None) is None and next(split,None) is None and
            seen==changed.keys(),"index coverage")
    result=dict(format=fmt,archive=digest(archive),size=archive.stat().st_size,
                retained=len(moved),replaced=len(changed),members=len(moved)+len(changed),
                symbols=count,unchanged_symbols=count-len(changed),public_names=names.hexdigest(),
                new_objects=new.hexdigest(),retained_objects=kept.hexdigest())
    save(out,(json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    print("PASS",result)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("fmt",choices=["coff","elf"])
    for item in ("original","filtered","archive","index","objects","out"):
        p.add_argument(item,type=Path)
    verify(**vars(p.parse_args()))
