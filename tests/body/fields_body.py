#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Rebuild all 70,712 replacement objects and verify every annotated instruction."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import pack,pack_into,unpack_from
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tests/fieldview"))
from project import project,records,require

RESULTS="77749bdd00bef3f445632546ac1124fc1355dade430d310f1396392ff4cc1ce4"


def frames(raw):
    i=0
    while i<len(raw):
        n=unpack_from("<I",raw,i)[0]
        i+=4
        require(0<n<=len(raw)-i,"record length")
        yield raw[i:i+n]
        i+=n


def save(path,content):
    with path.open("xb") as f:
        f.write(content)


def sha(b):
    return sha256(b).hexdigest()


def corrupt(b):
    require(b.startswith(b"\x7fELF") and unpack_from("<Q",b,40)[0]==64,"sample layout")
    yield b+b"\0"
    yield b[:-1]
    # A displaced table, overlap with the header/table/symbols, overlapping
    # relocation table, or a name table extending past the end.
    for off,n in [(40,65),(152,8),(152,128),(152,512),(216,720),(352,len(b))]:
        copy=bytearray(b)
        pack_into("<Q",copy,off,n)
        yield copy


def test(view,objects,out,first=0,stop=70):
    require(0<=first<stop<=70,"batch range")
    view=view.resolve(strict=True)
    out=out.resolve()
    out.mkdir(parents=True)
    meta=(objects/"Results.json").read_bytes()
    require(sha(meta)==RESULTS,"object hashes")
    pins=json.loads(meta)["hashes"]
    def run(mode,source,dest,rc=0):
        p=subprocess.run([view,mode,source,dest],cwd=out,capture_output=True,
                         stdin=subprocess.DEVNULL,timeout=3600)
        require(p.returncode==rc and (rc or not p.stderr) and dest.exists()==(rc==0),
                (mode,source,p.returncode,p.stderr[:160]))
    result={}
    for fmt in ("coff","elf"):
        counts=Counter()
        batches=[]
        for begin in range(first,stop,2):
            end=min(stop,begin+2)
            key=fmt+str(begin)
            chunks=[]
            for i in range(begin,end):
                name=f"{fmt}{i:03d}.obj"
                blob=(objects/name).read_bytes()
                require(sha(blob)==pins[name],name)
                chunks.append(blob)
            body=b"".join(chunks)
            count=sum(1 for b in frames(body))
            data=pack("<8sII",b"LEANOBJS",count,0)+body
            names=[out/(key+"."+s) for s in ("objs","fields","back","view")]
            raw,text,back,listing=names
            save(raw,data)
            run("dump-all",raw,text)
            run("build-all",text,back)
            require(back.read_bytes()==data,key)
            run("list-all",raw,listing)
            comments=listing.read_bytes()
            fields=text.read_bytes()
            require(fields[:16]==pack("<8sII",b"LEANTEXT",count,0),key)
            rows=zip(frames(body),frames(fields[16:]),records(comments),strict=True)
            for i,(obj,src,line) in enumerate(rows):
                expected,stats=project(obj,src)
                require(expected==line and stats["sections"]==1 and stats["bytes"]>0,(key,i))
                counts.update(stats)
                counts.update(objects=1)
                if begin*512+i==16055:
                    save(out/(fmt+".field64"),src)
                    save(out/(fmt+".txt"),line)
                    if fmt=="elf":
                        for j,bad in enumerate(corrupt(obj)):
                            name=out/f"invalid{j}.o"
                            save(name,bad)
                            run("dump",name,out/"invalid-output",1)
                            counts.update(rejected=1)
            batches.append(dict(first=begin,stop=end,objects=count,binary=sha(data),fields=sha(fields),view=sha(comments)))
            print("PASS",key,count,dict(counts),flush=True)
        if first==0 and stop==70:
            require(counts["objects"]==35356 and counts["bytes"]==(10559937 if fmt=="coff" else 10827066),dict(counts))
            require(counts["fixups"]==188019 and counts["directives"]==0,dict(counts))
        result[fmt]=dict(counts=dict(counts),batches=batches)
    save(out/"Fields.json",(json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    print("PASS all objects",sha((out/"Fields.json").read_bytes()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("view","objects","out"):
        p.add_argument(k,type=Path)
    p.add_argument("--first",type=int,default=0)
    p.add_argument("--stop",type=int,default=70)
    test(**vars(p.parse_args()))
