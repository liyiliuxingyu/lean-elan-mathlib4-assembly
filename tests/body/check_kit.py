#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Authenticate the stage 173 portable ZIP and all database blocks without running a binary."""
import argparse
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import zipfile
import zlib

from cases_body import CAPTURE, COUNT, digest, require, unpack
from catalog_body import RESULTS, FIELDS, ORDER

HERE=Path(__file__).resolve().parent
PREFIX="LeanAsm-Body/"


def database(page, inputs, table, hashes):
    head,tail=(HERE/"kit/Index.html.in").read_bytes().split(b"@DATABASE@")
    require(page.startswith(head) and page.endswith(tail),"page layout")
    meta,blocks=json.loads(page[len(head):-len(tail)])

    def raw(rec):
        size,pin,data=rec
        b=zlib.decompress(b64decode(data,validate=True))
        require(len(b)==size and digest(b)==pin,"catalog checksum")
        return b

    modules,rows,order,freq=json.loads(raw(meta))
    require(len(modules)==4578 and len(rows)==COUNT and order==ORDER and len(blocks)==277,"database")
    chunks={}
    total=0
    for bi,rec in enumerate(blocks):
        data=raw(rec)
        records=list(unpack(data))
        n=min(128,COUNT-128*bi)
        require(len(records)==7*n,bi)
        for j in range(n):
            i=128*bi+j
            a=rows[i]
            b=table[i].split(b"\t")
            require(int(b[0])==i and [s.decode() for s in b[1:3]]==modules[a[0]],i)
            require(b[3].decode()==a[1] and b[4].decode()==a[5] and int(b[5])==a[2] and int(b[7])==a[3],i)
            batch=i//512
            src=records[j]
            require(src==inputs[i] and digest(src)==b[9].decode(),i)
            for fmt,t in (("coff",0),("elf",1)):
                asm,obj,listing=[records[j+n*(k+t*3)] for k in (1,2,3)]
                for ext,s in (("asm",asm),("obj",obj)):
                    key=f"{fmt}{batch:03d}.{ext}"
                    h=chunks.setdefault(key,sha256())
                    h.update(len(s).to_bytes(4,"little"))
                    h.update(s)
                require(obj[:2]==b"\x64\x86" if not t else obj[:4]==b"\x7fELF",i)
                off,size=a[6+3*t:8+3*t]
                require(off==(140 if not t else unpack_from("<Q",obj,152)[0]) and off+size<=len(obj),i)
                require(listing.startswith(b"# .field64 ") and listing.count(b"\t# fixup ")==a[8],i)
                require(b".globl "+b[3]+b"\n" in asm,i)
            total+=1
    require(total==COUNT and len(chunks)==280,"catalog coverage")
    for k,h in chunks.items():
        require(h.hexdigest()==hashes[k],k)
    return total


def check(path):
    release=json.loads((HERE/"results.json").read_bytes())
    record=release["kit"]
    require(path.stat().st_size==record["bytes"] and digest(path.read_bytes())==record["sha256"],"archive SHA-256")
    raw=(HERE/"kit/pins.json").read_bytes()
    require(digest(raw)==record["manifest"],"manifest")
    pins=json.loads(raw)
    with zipfile.ZipFile(path) as z:
        names=sorted(pins)+["SHA256SUMS.txt"]
        require(len(set(k.casefold() for k in names))==len(names)==record["files"],"collision")
        require(sorted(z.namelist())==sorted(PREFIX+k for k in names),"inventory")
        require(sum(i.file_size for i in z.infolist())==record["expanded"],"payload size")
        def get(name):
            return z.read(PREFIX+name)
        require(get("SHA256SUMS.txt")=="".join(pins[k]+"  "+k+"\n" for k in sorted(pins)).encode(),"sums")
        for k,h in pins.items():
            require(digest(get(k))==h,k)
            mode=0o100755 if k=="Linux.sh" or (k.startswith("Linux/") and not k.endswith(".field64")) else 0o100644
            require(z.getinfo(PREFIX+k).external_attr>>16==mode,k)
        for host in ("Windows","Linux"):
            root=f"Evidence/{host}/"
            require(pins[root+"Results.json"]==RESULTS and pins[root+"Fields.json"]==FIELDS,host)
            require(json.loads(get(root+"Verify.json"))["table"]==pins[root+"Verified.tsv"],host)
            require(json.loads(get(root+"Runtime.json"))["counts"]==release["runtime"],host)
        require(pins["C/Source.bin"]==CAPTURE and pins["C/Body.tsv"]==release["corpus"]["table"],"input")
        hashes=json.loads(get("Evidence/Windows/Results.json"))["hashes"]
        inputs=[r for k in range(70) for r in unpack(get(f"C/C{k:03d}.bin"))]
        table=get("C/Body.tsv").splitlines()[1:]
        require(len(inputs)==len(table)==COUNT and inputs[16055]==get("Example/Input.c"),"inputs")
        total=database(get("Index.html"),inputs,table,hashes)
    print("PASS",len(names),"files,",total,"functions, 280 COFF/ELF assembly and object checksums")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path)
    check(p.parse_args().archive)
