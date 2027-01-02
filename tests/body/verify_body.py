#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check code, operating-system ABI, fixups, unwind tables and independent assembly."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
from cases_body import digest, records, unpack, save, require, BATCHES
from inspect_body import inspect, aggregate, compare


def blocks(inputs,objects,fmt,first=0,stop=BATCHES):
    elf=fmt=="elf"
    rows=list(records((inputs/"Source.bin").read_bytes()))
    for i in range(first,stop):
        sample=rows[512*i:512*i+512]
        base=objects/f"{fmt}{i:03d}"
        obj=base.with_suffix(".obj").read_bytes()
        asm=base.with_suffix(".asm").read_bytes()
        require(base.with_suffix(".back").read_bytes()==obj,(i,"binary"))
        require(base.with_suffix(".direct").read_bytes()==asm,(i,"text"))
        compiled=[]
        for row,blob,source in zip(sample,unpack(obj),unpack(asm),strict=True):
            body,refs=inspect(row,elf,blob,source)
            compiled.append((row,source,body,refs))
        yield i,compiled


def verify(inputs,objects,fmt,out,llvm=None,gas=None,first=0,stop=BATCHES):
    out=out.resolve()
    out.mkdir(parents=True)
    elf=fmt=="elf"
    engines=[]
    if llvm:
        target="x86_64-unknown-linux-musl" if elf else "x86_64-w64-windows-gnu"
        engines.append(("llvm",[llvm,"-cc1as","-triple",target,"-filetype","obj","-target-cpu","x86-64","-target-feature","+fast-15bytenop"]))
    if gas:
        engines.append(("gas",[gas,"--64"]))
    require(engines and 0<=first<stop<=BATCHES,"settings")
    totals=Counter()
    table=["number\tbytes\tfixups\tcode_sha256\tlisting_sha256"]
    hashes={}
    for i,rows in blocks(inputs,objects,fmt,first,stop):
        path=out/f"Group{i:03d}.s"
        save(path,aggregate(rows))
        for step,args in engines:
            dest=out/f"Group{i:03d}.{step}.o"
            proc=subprocess.run(args+["-o",dest,path],cwd=out,capture_output=True,stdin=subprocess.DEVNULL,timeout=1800)
            require(not proc.returncode and not proc.stderr and not proc.stdout,(i,step,proc.returncode,proc.stderr[:400]))
            blob=dest.read_bytes()
            hashes[dest.name]=digest(blob)
            compare(rows,blob,elf)
        for row,src,b,refs in rows:
            totals.update(functions=1,bytes=len(b),fixups=len(refs),unwind=int(not elf))
            totals["calls"]+=sum(b[p-1]==232 for p,n,k in refs)
            totals["self"]+=src.count(b"lea r11, [rip+0b]")
            table.append(f"{row[0]}\t{len(b)}\t{len(refs)}\t{digest(b)}\t{digest(src)}")
        print("PASS",fmt,i,dict(totals),flush=True)
    data=("\n".join(table)+"\n").encode()
    save(out/"Verified.tsv",data)
    report=dict(format=fmt,counts=dict(totals),table=digest(data),first=first,stop=stop,assembly=hashes)
    save(out/"Report.json",(json.dumps(report,indent=2,sort_keys=True)+"\n").encode())


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("inputs","objects","fmt","out"):
        if k=="fmt":
            p.add_argument(k,choices=["coff","elf"])
        else:
            p.add_argument(k,type=Path)
    p.add_argument("--llvm")
    p.add_argument("--gas")
    p.add_argument("--first",type=int,default=0)
    p.add_argument("--stop",type=int,default=BATCHES)
    verify(**vars(p.parse_args()))
