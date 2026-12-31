#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compact offline web catalog of the exact outputs. No emulated compiler."""
import argparse
from base64 import b64encode
import csv
import json
from pathlib import Path
import zlib
from verify_make import INDEX,require,digest,unpack,save,parse_make,check
from cases_call import parse_call
from cases import parse as parse_leaf

RESULTS="9567c7d7d009620e8ef4db374b8c81fa8fd49b2d34cb94349aaf78ef3b775fcb"
CHAINS="b4a62b716883da23febdff9fdb19d773ccc33c001f6106be0e2b686d1ebde699"
TOTAL=10758


def compact(payload):
    blob=zlib.compress(payload,6)
    require(zlib.decompress(blob)==payload,"DEFLATE roundtrip")
    return [len(payload),digest(payload),b64encode(blob).decode("ascii")]


def rows(path,pin):
    require(digest(path.read_bytes())==pin,path)
    with path.open(encoding="ascii",newline="") as f:
        yield from csv.DictReader(f,delimiter="\t")


def callback_code(links,roots):
    # Keep the actual reachable definitions, including both target ABIs,
    # so that tracing a callback works with a single disconnected page.
    d=links.parent.parent
    def pieces(kind,name,pin,start):
        data=(d/kind/name).read_bytes()
        require(digest(data)==pin,name)
        cases=data.split(start)[1:]
        require(len(cases)==31811,name)
        return [start+x for x in cases]

    src=pieces("coff","Chains.c","69a3f6ad15aa94182449d4f3785214a5d79e565f84469948b4c34d4c61542588",b"LEAN_EXPORT ")
    win=pieces("coff","Chains.s","fcdfd081a6cbe2bca23e1df04e80632b1566e58796912094ddc1a66286a0eb8b",b".intel_syntax noprefix\n")
    lin=pieces("elf","Chains.s","48d84302a2e0488d300a61cd80c02032df8899f0c465579541b610682ca5a90b",b".intel_syntax noprefix\n")
    symbols={c.split(b"(",1)[0].split()[-1].decode():i for i,c in enumerate(src)}
    require(len(symbols)==len(src),"symbols")
    records={}
    for fn,(dest,depth) in roots.items():
        k=fn
        for step in range(depth+1):
            idx=symbols[k]
            c=src[idx].removesuffix(b"\n")
            a,b=win[idx],lin[idx]
            token=b".globl "+k.encode()+b"\n"
            require(token in a and token in b,k)
            p=parse_call(c) if step<depth else parse_leaf(c)
            require(p and p[0]==k,k)
            nxt=p[2] if step<depth else ""
            if not nxt:
                require(dest==k,k)
            records[k]=[c.decode(),a.decode(),b.decode(),nxt]
            k=nxt
    return records


def bundle(inputs,objects,links,verify=True):
    require(digest((objects/"Results.json").read_bytes())==RESULTS,"verified objects")
    hashes=json.loads((objects/"Results.json").read_bytes())["hashes"]
    leaf={int(r["number"]):[int(r["leaf_id"]),int(r["calls"]),r["leaf"],r["name"]] for r in rows(links,CHAINS)}
    roots={}
    require(len(leaf)==16058,"closed chains")
    names={v["name"]:i for i,v in enumerate(rows(inputs/"Make.tsv",INDEX))}
    require(len(names)==TOTAL,"names")
    lines=iter(rows(inputs/"Make.tsv",INDEX))
    catalog=[]
    parts=[]
    modules={}
    size=0
    for batch in range(22):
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
            end,depth,dest,fn=leaf.get(int(r["next"]),[-1,0,"",""])
            require((r["link"]=="complete")==bool(depth) and (r["link"]=="new")==bool(to>=0),i)
            if depth:
                require(fn==r["target"],i)
                roots[fn]=(dest,depth)
            if verify:
                plan=parse_make(c)
                require(plan and plan[0]==name and plan[2]==r["target"],i)
                check(plan,False,coff,win)
                check(plan,True,elf,linux)
            def numbers(field):
                return list(map(int,r[field].split(","))) if r[field] else []
            catalog.append([idx,name,to,end,depth,int(r["arity"]),numbers("fields"),numbers("retains"),
                            int(r["tag_or_arity"]),r["target"],r["link"],int(r["next"])])
        if batch%50==49:
            print("PASS",batch+1,len(catalog),size,flush=True)
    require(len(catalog)==TOTAL and next(lines,None) is None and len(modules)==2000,"catalog")
    require(len(roots)==75 and sum(bool(r[4]) for r in catalog)==298,"real callbacks")
    code=callback_code(links,roots)
    meta=json.dumps([list(modules),catalog,code],separators=(",",":")).encode()
    return json.dumps([compact(meta),parts],separators=(",",":")).encode()


def build(inputs,objects,links,template,out):
    data=bundle(inputs,objects,links)
    t=template.read_bytes()
    require(t.count(b"@CATALOG@")==1,"template")
    save(out,t.replace(b"@CATALOG@",data))
    print("PASS",len(data),digest(data),out.stat().st_size,digest(out.read_bytes()))


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    for name in ["inputs","objects","links","template","out"]:
        a.add_argument(name,type=Path)
    build(**vars(a.parse_args()))
