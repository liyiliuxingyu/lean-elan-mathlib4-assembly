#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compact offline web catalog of the exact outputs. No emulated compiler."""
import argparse
from base64 import b64encode
import csv
import json
from pathlib import Path
import zlib
from verify_init import INDEX,require,digest,unpack,save,parse,check

RESULTS="ed22effbeced7939f697cd8bcfb7a16f621016b81d8e57e4b41a42ecefedee37"
TOTAL=33860


def compact(payload):
    blob=zlib.compress(payload,6)
    require(zlib.decompress(blob)==payload,"DEFLATE roundtrip")
    return [len(payload),digest(payload),b64encode(blob).decode("ascii")]


def rows(path,pin):
    require(digest(path.read_bytes())==pin,path)
    with path.open(encoding="ascii",newline="") as f:
        yield from csv.DictReader(f,delimiter="\t")


def bundle(inputs,objects):
    from verify_init import BATCH
    from cases_init import START
    require(digest((objects/"Results.json").read_bytes())==RESULTS,"verified objects")
    hashes=json.loads((objects/"Results.json").read_bytes())["hashes"]
    lines=list(rows(inputs/"Init.tsv",INDEX))
    names={r["name"]:i for i,r in enumerate(lines)}
    require(len(lines)==len(names)==TOTAL,"rows")
    raw=(inputs/"Batches.json").read_bytes()
    require(digest(raw)==BATCH,"batch pins")
    blocks=json.loads(raw)
    missing={}
    parts=[]
    catalog=[]
    modules={}
    known=0
    for batch,b in enumerate(blocks):
        key=f"{batch:03d}"
        raw=[(inputs/b["file"]).read_bytes()]
        require(digest(raw[0])==b["sha256"] and b["first"]==len(catalog),b)
        for t in ["coff","elf"]:
            for suffix in [".obj",".asm"]:
                k=t+key+suffix
                payload=(objects/k).read_bytes()
                require(digest(payload)==hashes[k],k)
                raw.append(payload)
        parts.append(compact(b"".join(raw)))
        for j,(c,coff,win,elf,linux) in enumerate(zip(*(unpack(v)for v in raw),strict=True)):
            i=b["first"]+j
            r=lines[i]
            require(int(r["number"])==len(catalog)==i and digest(c)==r["c_sha256"],i)
            require(int(r["batch"])==batch and int(r["item"])==j,i)
            m=(r["group"],r["module"])
            idx=modules.setdefault(m,len(modules))
            plan=parse(c.decode("ascii"))
            require(plan and plan[0]==r["name"],i)
            check(plan,False,coff,win)
            check(plan,True,elf,linux)
            links=[]
            for k in plan[3]:
                if k in names:
                    links.append(names[k])
                    known+=1
                else:
                    links.append(-1-missing.setdefault(k,len(missing)))
            catalog.append([idx,plan[0],plan[1],plan[2],links,batch,j])
        require(len(catalog)==b["end"],b["end"])
    require(len(catalog)==TOTAL and known==142748 and len(modules)==12118,"catalog")
    meta=json.dumps([list(modules),catalog,list(missing),[r["first"]for r in blocks]+[TOTAL]],separators=(",",":")).encode()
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
