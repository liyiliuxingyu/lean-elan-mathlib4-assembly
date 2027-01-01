#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Partition definitions so a controlled dependency never masks a local symbol."""
from pathlib import Path
import json
import csv
import re
import sys
from cases_init import unpack, save, digest, require, parse, FLAGS
from verify_init import INDEX, BATCH


def groups(inputs, out=None, elf=False, span=2048):
    require(digest((inputs/"Init.tsv").read_bytes())==INDEX, "index")
    raw=(inputs/"Batches.json").read_bytes()
    require(digest(raw)==BATCH, "batch index")
    target="elf" if elf else "coff"
    parts=[]
    serial=0
    with (inputs/"Init.tsv").open(encoding="utf8",newline="") as f:
        rows=csv.DictReader(f,delimiter="\t")
        for b,spec in enumerate(json.loads(raw)):
            data=(inputs/spec["file"]).read_bytes()
            require(digest(data)==spec["sha256"],b)
            if out:
                objects=unpack((out/f"{target}{b:03d}.obj").read_bytes())
                texts=unpack((out/f"{target}{b:03d}.asm").read_bytes())
            for j,c in enumerate(unpack(data)):
                i=spec["first"]+j
                r=next(rows)
                plan=parse(c.decode("ascii"))
                require(plan and r["name"]==plan[0] and int(r["number"])==i and digest(c)==r["c_sha256"],i)
                name,kind,boot,calls=plan
                item=(i,plan,c,next(objects) if out else b"",next(texts) if out else b"")
                for g,(local,used,items) in enumerate(parts):
                    if name not in used and local.isdisjoint(calls):
                        break
                else:
                    g=len(parts)
                    local,used,items=set(),set(),[]
                    parts.append((local,used,items))
                local.add(name)
                used.update(calls)
                items.append(item)
                if len(items)==span:
                    yield serial,items
                    serial+=1
                    parts[g]=(set(),set(),[])
            if out:
                require(next(objects,None) is None and next(texts,None) is None,b)
        require(next(rows,None) is None,"incomplete table")
    for local,used,items in parts:
        if items:
            yield serial,items
            serial+=1


def targets(rows):
    calls=dict.fromkeys(k for _,plan,*_ in rows for k in plan[3])
    defined=set(p[0] for _,p,*_ in rows)
    require(len(defined)==len(rows) and defined.isdisjoint(calls),"ambiguous symbol")
    return list(calls)


def control(rows):
    data=[b"#include <lean/lean.h>\nextern void lean_initialize(void);\n",
          b"extern void lean_initialize_runtime_module(void);\n"]
    for t in targets(rows):
        data.append(f"extern lean_object* {t}(uint8_t);\n".encode())
    for i,plan,c,_,_ in rows:
        # C gave each translation unit a private flag. Keep its identity
        # when compiling all definitions of this test block together.
        flag=FLAGS[plan[1]]
        data.append(f"static bool init_{i} = false;\n#define {flag} init_{i}\n".encode())
        data.extend([c,f"\n#undef {flag}\n".encode()])
    return b"".join(data)


def combined(rows):
    # Only file-local labels need disambiguating in the single GAS unit.
    return b"".join(asm.replace(b".L",f".L{i}_".encode()) for i,plan,c,o,asm in rows)


def prepare(inputs,dest):
    dest.mkdir(parents=True)
    results=[]
    for n,rows in groups(inputs):
        body=control(rows)
        save(dest/f"Block{n:02d}.c",body)
        results.append([n,len(rows),len(body),digest(body)])
    require(sum(r[1] for r in results)==33860,"count")
    save(dest/"Controls.json",(json.dumps(results,indent=2)+"\n").encode())
    print("PASS C controls",len(results),sum(r[2] for r in results),digest((dest/"Controls.json").read_bytes()))


if __name__=="__main__":
    prepare(Path(sys.argv[1]),Path(sys.argv[2]))
