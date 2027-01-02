#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compact offline web catalog of the exact outputs. No emulated compiler."""
import argparse
from base64 import b64encode
import csv
import json
from pathlib import Path
import zlib
from verify_apply import INDEX,require,digest,unpack,save,parse,check,recipe

RESULTS="4e851c8c47071885a9c890f0bcd7a24402e5a93a248b0bdb4f048ab9c5de17b6"
TOTAL=9663


def compact(payload):
    blob=zlib.compress(payload,6)
    require(zlib.decompress(blob)==payload,"DEFLATE roundtrip")
    return [len(payload),digest(payload),b64encode(blob).decode("ascii")]


def rows(path,pin):
    require(digest(path.read_bytes())==pin,path)
    with path.open(encoding="utf8",newline="") as f:
        yield from csv.DictReader(f,delimiter="\t")


def evidence(folder):
    report=json.loads((folder/"Results.json").read_bytes())
    table=[]
    with (folder/"Verified.tsv").open(encoding="ascii",newline="") as f:
        for i,r in enumerate(csv.DictReader(f,delimiter="\t")):
            require(int(r["number"])==i and len(r["sha256"])==64,"image row")
            table.append([int(r["address"],16),r["sha256"]])
    require(report["counts"]["functions"]==len(table)==TOTAL,"image extent")
    return [report["executable"],{k:int(v,16) for k,v in report["targets"].items()},table]


def bundle(inputs,objects,windows,linux,verify=True, extra=None):
    require(digest((objects/"Results.json").read_bytes())==RESULTS,"verified objects")
    hashes=json.loads((objects/"Results.json").read_bytes())["hashes"]
    lines=iter(rows(inputs/"Apply.tsv",INDEX))
    catalog=[]
    parts=[]
    modules={}
    size=0
    for batch in range(19):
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
        for j,(c,coff,win,elf,elfasm) in enumerate(zip(*(unpack(b) for b in raw),strict=True)):
            i=batch*512+j
            r=next(lines)
            require(int(r["number"])==i==len(catalog) and digest(c)==r["c_sha256"],i)
            name=r["name"]
            m=(r["group"],r["module"])
            idx=modules.setdefault(m,len(modules))
            plan=parse(c)
            require(plan and plan[0]==name,i)
            if verify:
                check(plan,False,coff,win)
                check(plan,True,elf,elfasm)
            seq=plan[2]
            def locations(abi):
                return [len(recipe((name,plan[1],seq[:k]),abi)[0]) for k in range(len(seq))]
            arities=[len(a)-2 for a in seq if a[0]=="apply"]
            catalog.append([idx,name,plan[1],seq,locations(False),locations(True),arities,
                            int(r["gets"]),int(r["increments"]),int(r["drops"]),int(r["boxes"])])
            if extra:
                catalog[-1].append(extra(i,plan))
        print("PASS",batch+1,len(catalog),size,flush=True)
    require(len(catalog)==TOTAL and next(lines,None) is None and len(modules)==2590,"catalog")
    meta=json.dumps([list(modules),catalog,evidence(windows),evidence(linux)],separators=(",",":")).encode()
    return json.dumps([compact(meta),parts],separators=(",",":")).encode()


def build(inputs,objects,windows,linux,template,out):
    data=bundle(inputs,objects,windows,linux)
    t=template.read_bytes()
    require(t.count(b"@CATALOG@")==1,"template")
    save(out,t.replace(b"@CATALOG@",data))
    print("PASS",len(data),digest(data),out.stat().st_size,digest(out.read_bytes()))


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    for name in ["inputs","objects","windows","linux","template","out"]:
        a.add_argument(name,type=Path)
    build(**vars(a.parse_args()))
