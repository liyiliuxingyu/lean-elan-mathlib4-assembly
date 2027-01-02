#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compact offline web catalog of the exact outputs. No emulated compiler."""
import argparse
from base64 import b64encode
import csv
import json
from pathlib import Path
import zlib
from verify_global import INDEX,require,digest,unpack,save,check,TOTAL
from linked_global import RESULTS



def compact(payload):
    blob=zlib.compress(payload,6)
    require(zlib.decompress(blob)==payload,"DEFLATE roundtrip")
    return [len(payload),digest(payload),b64encode(blob).decode("ascii")]


def rows(path,pin):
    require(digest(path.read_bytes())==pin,path)
    with path.open(encoding="utf8",newline="") as f:
        yield from csv.DictReader(f,delimiter="\t")


def evidence(folder,catalog):
    images = json.loads((folder/"Images.json").read_bytes())
    live = images["Live"]
    table = []
    for i,r in enumerate(rows(folder/"Verified.tsv",live["table"])):
        targets = [int(x,16) for x in r["targets"].split(",")]
        require(int(r["number"]) == i and len(r["sha256"]) == 64, "image row")
        require(len(targets)==(4 if catalog[i][3]=="once" else 1), i)
        table.append([int(r["address"],16), targets, r["sha256"]])
    require(live["counts"]["functions"]==len(table)==TOTAL,"image extent")
    trace = (folder/"Execution.txt").read_text("ascii").splitlines()[0]
    require(len(trace)==TOTAL, "runtime trace")
    picked = []
    for k in ("Mathlib","Binomial","Shift","Dispatch"):
        active = [int(r["number"]) for r in rows(folder/(k+".tsv"),images[k]["table"])]
        require(len(active)==images[k]["counts"].get("functions",0), k)
        picked.append(active)
    return [live["executable"],table,trace,picked]


def bundle(inputs,objects,windows,linux,verify=True):
    require(digest((objects/"Results.json").read_bytes())==RESULTS,"verified objects")
    hashes=json.loads((objects/"Results.json").read_bytes())["hashes"]
    lines=iter(rows(inputs/"Global.tsv",INDEX))
    catalog=[]
    parts=[]
    modules={}
    size=0
    for batch in range(30):
        key=f"{batch:03d}"
        raw=[(inputs/("C"+key+".bin")).read_bytes()]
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
            require(int(r["number"])==i==len(catalog) and digest(c)==r["input_sha256"],i)
            name=r["name"]
            m=(r["group"],r["module"])
            idx=modules.setdefault(m,len(modules))
            plan=name,r["kind"],r["base"]
            if verify:
                check(plan,False,coff,win)
                check(plan,True,elf,elfasm)
            catalog.append([idx,name,int(r["argc"]),r["kind"],r["base"]])
        print("PASS",batch+1,len(catalog),size,flush=True)
    require(len(catalog)==TOTAL and next(lines,None) is None and len(modules)==2093,"catalog")
    w=evidence(windows,catalog)
    l=evidence(linux,catalog)
    require(w[2]==l[2],"observed state differs")
    meta=json.dumps([list(modules),catalog,w,l],separators=(",",":")).encode()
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
