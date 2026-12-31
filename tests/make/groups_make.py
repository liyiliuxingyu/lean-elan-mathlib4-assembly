#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build one fixture for a complete set of object producers and optional compiler controls."""
from pathlib import Path
import argparse
import csv
import json
from verify_make import check,save,require,unpack,parse_make,INDEX,digest,ALLOC
from native import archive


def rows(inputs,objects=None,elf=False):
    require(digest((inputs/"Make.tsv").read_bytes())==INDEX,"Make.tsv")
    results=[]
    prefix="elf" if elf else "coff"
    if objects:
        hashes=json.loads((objects/"Results.json").read_bytes())["hashes"]
    with (inputs/"Make.tsv").open(encoding="ascii",newline="") as f:
        table=csv.DictReader(f,delimiter="\t")
        for b in range(22):
            stem=prefix+f"{b:03d}"
            bodies=list(unpack((inputs/f"C{b:03d}.batch").read_bytes()))
            if objects:
                parts=[]
                for ext in (".obj",".asm"):
                    file=stem+ext
                    data=(objects/file).read_bytes()
                    require(digest(data)==hashes[file],file)
                    parts.append(list(unpack(data)))
                raw,asm=parts
            else:
                raw=asm=[b""]*len(bodies)
            for c,o,s in zip(bodies,raw,asm,strict=True):
                r=next(table)
                plan=parse_make(c)
                i=len(results)
                require(int(r["number"])==i and digest(c)==r["c_sha256"] and plan[0]==r["name"],r)
                if objects:
                    check(plan,elf,o,s)
                results.append((i,plan,c,o,s))
        require(next(table,None) is None and len(results)==10758,"incomplete corpus")
    return results


def callbacks(items):
    local={p[0]:p[1] for i,p,c,o,s in items}
    require(len(local)==len(items),"duplicate definition")
    external={}
    for i,p,c,o,s in items:
        if p[2]:
            target,n=p[2],p[3]
            require(local.get(target,n)==n and external.setdefault(target,n)==n,p)
    return local,external


def original(items):
    local,called=callbacks(items)
    result=["#include <lean/lean.h>\n"]
    for name,arity in sorted(called.items()):
        prefix="LEAN_EXPORT" if name in local else "extern"
        args=", ".join(["lean_object*"]*arity)
        result.append(f"{prefix} lean_object* {name}({args});\n")
    return "".join(result).encode()+b"\n".join(x[2] for x in items)+b"\n"


def partition(items):
    # Keep every PC-relative reference external to the corresponding
    # input object so that GAS cannot fold it into a local displacement.
    blocks={}
    targets={p[0]:p[2] for i,p,c,o,s in items}
    for entry in items:
        k=entry[1][0]
        seen=set()
        while k in targets:
            require(k not in seen,k)
            seen.add(k)
            k=targets[k]
        blocks.setdefault(len(seen),[]).append(entry)
    for key,b in sorted(blocks.items()):
        local,called=callbacks(b)
        require(not set(local).intersection(called),key)
        yield key,b


def table(items,real_targets=()):
    local,called=callbacks(items)
    lines=[".data",".balign 8","table:"]
    for i,(name,n,target,tag,fields,keep),c,o,s in items:
        lines.append(f".quad {name},{target or '0'}")
        lines.append(f".long {tag},{len(fields)},{len(keep)},{i}")
        if fields:
            lines.append(".long "+",".join(map(str,fields)))
        if len(fields)<64:
            lines.append(f".zero {4*(64-len(fields))}")
        if keep:
            lines.append(".byte "+",".join(map(str,keep)))
        if len(keep)<16:
            lines.append(f".zero {16-len(keep)}")
    lines.extend([f".equ entries,{len(items)}","success:",".ifdef REAL_RUNTIME",
        f'    .ascii "PASS {len(items)} outputs, {7*len(items)} checks with runtime\\n"',".else",
        f'    .ascii "PASS {len(items)} outputs, {6*len(items)} checks with control allocator\\n"',
        ".endif",".equ success_size,.-success",".text"])
    for name in sorted(set(called)-set(local)-set(real_targets)):
        lines.extend([".globl "+name,name+":","    ud2"])
    return ("\n".join(lines)+"\n").encode()


def prepare(inputs,out):
    out.mkdir(parents=True)
    data=rows(inputs)
    save(out/"Control.c",original(data))
    save(out/"Plan.inc",table(data))
    print("PASS",len(data),[(k,len(block)) for k,block in partition(data)],digest((out/"Control.c").read_bytes()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs",type=Path)
    p.add_argument("out",type=Path)
    prepare(**vars(p.parse_args()))
