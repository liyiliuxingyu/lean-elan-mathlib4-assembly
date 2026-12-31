#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compact offline web catalog of the exact outputs. No emulated compiler."""
import argparse
from base64 import b64encode
import csv
import json
from pathlib import Path
import zlib
from verify_mix import INDEX,require,digest,unpack,save,parse,check

RESULTS="159da5e147f0f42a7f68b0f019d25f2e3c5366f27515647e9e2768262d36858b"
TOTAL=57250


def compact(payload):
    blob=zlib.compress(payload,6)
    require(zlib.decompress(blob)==payload,"DEFLATE roundtrip")
    return [len(payload),digest(payload),b64encode(blob).decode("ascii")]


def rows(path,pin):
    require(digest(path.read_bytes())==pin,path)
    with path.open(encoding="ascii",newline="") as f:
        yield from csv.DictReader(f,delimiter="\t")


def bundle(inputs,objects,verify=True):
    require(digest((objects/"Results.json").read_bytes())==RESULTS,"verified objects")
    hashes=json.loads((objects/"Results.json").read_bytes())["hashes"]
    ends={}
    table=list(rows(inputs/"Mix.tsv",INDEX))
    for i,r in enumerate(table):
        if r["link"]=="Make":
            ends[i]=(int(r["next"]),1)
    direct=ends.copy()
    for i,r in enumerate(table):
        if r["link"]=="Mix" and int(r["next"]) in direct:
            ends[i]=(direct[int(r["next"])][0],2)
    require(ends=={35635:(1319,1),35636:(1319,2),35674:(1339,1),35675:(1339,2)},ends)
    names={v["name"]:i for i,v in enumerate(rows(inputs/"Mix.tsv",INDEX))}
    require(len(names)==TOTAL,"names")
    lines=iter(rows(inputs/"Mix.tsv",INDEX))
    catalog=[]
    parts=[]
    modules={}
    size=0
    for batch in range(112):
        key=f"{batch:03d}"
        raw=[(inputs/("C"+key+".batch")).read_bytes()]
        for t in ["coff","elf"]:
            for suffix in [".obj",".asm"]:
                fname=t+key+suffix
                b=(objects/fname).read_bytes()
                require(digest(b)==hashes[fname],fname)
                raw.append(b)
        payload=b"".join(raw)
        size+=len(payload)
        parts.append(compact(payload))
        for j,(c,coff,win,elf,linux) in enumerate(zip(*(unpack(b) for b in raw),strict=True)):
            i=batch*512+j
            r=next(lines)
            require(int(r["number"])==i==len(catalog) and digest(c)==r["c_sha256"],i)
            name=r["name"]
            to=names.get(r["target"],-1)
            m=(r["group"],r["module"])
            idx=modules.setdefault(m,len(modules))
            end,depth=ends.get(i,[-1,0])
            if verify:
                plan=parse(c.decode("ascii"))
                require(plan and plan[0]==name and plan[2]==r["target"],i)
                check(plan,False,coff,win)
                check(plan,True,elf,linux)
            catalog.append([idx,name,to,end,depth,len(r["signature"])-1,r["arguments"],r["drops"],
                            r["signature"],r["abi"],r["early"],int(r["box"]),r["target"]])
        if batch%50==49:
            print("PASS",batch+1,len(catalog),size,flush=True)
    require(len(catalog)==TOTAL and next(lines,None) is None and len(modules)==2884,"catalog")
    for i,row in enumerate(catalog):
        nxt,end,depth=row[2:5]
        if depth==2:
            require(nxt>=0 and catalog[nxt][3:5]==[end,1],i)
        if depth==1:
            require(nxt<0,i)
    meta=json.dumps([list(modules),catalog],separators=(",",":")).encode()
    return json.dumps([compact(meta),parts],separators=(",",":")).encode()


def build(inputs,objects,template,out):
    data=bundle(inputs,objects)
    t=template.read_bytes()
    require(t.count(b"@CATALOG@")==1,"template")
    save(out,t.replace(b"@CATALOG@",data))
    print("PASS",len(data),digest(data),out.stat().st_size,digest(out.read_bytes()))


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    for name in ["inputs","objects","template","out"]:
        a.add_argument(name,type=Path)
    build(**vars(a.parse_args()))
