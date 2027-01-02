#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a searchable offline catalog using actual C, listings, native objects and field projections."""
import argparse
from base64 import b64encode
from collections import Counter
import json
from pathlib import Path
from struct import unpack_from
import sys
import zlib
from cases_body import BATCHES,COUNT,digest,frame,records,save,unpack,require
from inspect_body import inspect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"fieldview"))
from project import records as views

RESULTS="77749bdd00bef3f445632546ac1124fc1355dade430d310f1396392ff4cc1ce4"
FIELDS="3339523cc667f4c4c944af7d5da24cd7312852da521d6d9ac21c61f60eee6070"
ORDER="call apply get inc dec inc_ref dec_ref n box nat ctor field clos set const addr once".split()


def pack_bytes(b):
    z=zlib.compress(b,6)
    require(zlib.decompress(z)==b,"corrupt block")
    return [len(b),digest(b),b64encode(z).decode("ascii")]


def bundle(inputs,objects,fields):
    obj=(objects/"Results.json").read_bytes()
    fld=(fields/"Fields.json").read_bytes()
    require(digest(obj)==RESULTS and digest(fld)==FIELDS,"pinned objects and fields")
    pins=json.loads(obj)["hashes"]
    stats=json.loads(fld)
    rows=list(records((inputs/"Source.bin").read_bytes()))
    modules=[]
    mod_id={}
    catalog=[]
    blocks=[]
    frequencies=Counter()
    for start in range(0,BATCHES,2):
        subs=rows[start*512:(start+2)*512]
        sources=[[r[6] for r in subs]]
        sizes=[[] for r in subs]
        for fmt in ("coff","elf"):
            chunks=[]
            for ext in ("asm","obj"):
                bodies=[]
                for k in (start,start+1):
                    key=f"{fmt}{k:03d}.{ext}"
                    data=(objects/key).read_bytes()
                    require(digest(data)==pins[key],key)
                    bodies.extend(unpack(data))
                chunks.append(bodies)
            proof=stats[fmt]["batches"][start//2]
            raw=(fields/(fmt+str(start)+".view")).read_bytes()
            require(digest(raw)==proof["view"] and len(subs)==proof["objects"],"projection")
            comments=list(views(raw))
            chunks.append(comments)
            sources.extend(chunks)
            for j,(row,asm,blob,display) in enumerate(zip(subs,*chunks,strict=True)):
                code,fixes=inspect(row,fmt=="elf",blob,asm)
                offset=140 if fmt=="coff" else unpack_from("<Q",blob,152)[0]
                require(blob[offset:offset+len(code)]==code,row[0])
                require(display.startswith(b"# .field64 ") and display.count(b"\t# fixup ")==len(fixes),row[0])
                sizes[j].extend([offset,len(code),len(fixes)])
        for j,(i,m,g,name,member,raw,feed,plan) in enumerate(subs):
            if m not in mod_id:
                mod_id[m]=len(modules)
                modules.append([m,g])
            ops=[op[0] for op in plan["ops"]]
            flags=sum(1<<ORDER.index(k) for k in set(ops))
            frequencies.update(ops)
            require(i==len(catalog) and sizes[j][2]==sizes[j][5],i)
            catalog.append([mod_id[m],name,len(plan["args"]),len(ops),flags,member,*sizes[j][:5]])
        for z in range(0,len(subs),128):
            b=b"".join(frame(r) for group in sources for r in group[z:z+128])
            blocks.append(pack_bytes(b))
        print("Indexed",len(catalog),len(blocks),flush=True)
    require(len(modules)==4578 and len(catalog)==COUNT and len(blocks)==277, "catalog size")
    keys=json.dumps([modules,catalog,ORDER,frequencies],separators=(",",":"),sort_keys=True).encode()
    return json.dumps([pack_bytes(keys),blocks],separators=(",",":")).encode()


def render(database,out):
    template=Path(__file__).with_name("kit")/"Index.html.in"
    source=template.read_bytes()
    require(source.count(b"@DATABASE@")==1 and b"<" not in database,"template")
    html=source.replace(b"@DATABASE@",database)
    save(out,html)
    print("PASS page",len(html),digest(html))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("inputs","objects","fields","out"):
        p.add_argument(k,type=Path)
    arg=p.parse_args()
    render(bundle(arg.inputs,arg.objects,arg.fields),arg.out)
