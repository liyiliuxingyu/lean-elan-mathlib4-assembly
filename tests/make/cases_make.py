#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Recognize closed allocation expressions and resolve every closure function."""
from collections import Counter
from pathlib import Path
import argparse
import csv
import json
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"call"))
from cases_call import V,HEADER,DECL,RET,walk,signature,frame,unpack,digest,save,require
from verify_call import INDEX as CALLS
from verify import LEAF

NUM=r"(0|[1-9][0-9]{0,9})"
BOX=re.compile(r"("+V+r")\s*=\s*lean_box\s*\(\s*"+NUM+r"\s*\)",re.ASCII)
INC=re.compile(r"lean_inc(_ref)?\s*\(\s*("+V+r")\s*\)",re.ASCII)
CTOR=re.compile(r"("+V+r")\s*=\s*lean_alloc_ctor\s*\(\s*"+NUM+r"\s*,\s*"+NUM+r"\s*,\s*0\s*\)",re.ASCII)
CLOSURE=re.compile(r"("+V+r")\s*=\s*lean_alloc_closure\s*\(\s*\(\s*void\s*\*\s*\)\s*"
                   r"\(\s*(l(?:p)?_\w+)\s*\)\s*,\s*"+NUM+r"\s*,\s*"+NUM+r"\s*\)",re.ASCII)
SET=re.compile(r"lean_(ctor|closure)_set\s*\(\s*("+V+r")\s*,\s*"+NUM+r"\s*,\s*("+V+r")\s*\)",re.ASCII)


def parse_make(data):
    if not 1<=len(data)<=65536 or not data.isascii() or b"\0" in data:
        return
    m=HEADER.fullmatch(data.decode().strip(" \r\n\t\v\f"))
    if not m or len(m[1])>2047:
        return
    args=[]
    if m[2].strip():
        for param in m[2].split(","):
            d=DECL.fullmatch(param.strip())
            if not d or d[1] in args or len(args)>=64:
                return
            args.append(d[1])
    lines=[z.strip() for z in m[3].split(";")]
    if len(lines)<4 or lines.pop():
        return
    ret=RET.fullmatch(lines.pop())
    names=[]
    while lines and (d:=DECL.fullmatch(lines[0])):
        if d[1] in args or d[1] in names or len(names)>=32:
            return
        names.append(d[1])
        lines.pop(0)
    if not ret or not names or ret[1]!=names[-1]:
        return
    # Small tagged numbers use a negative slot so index zero is unambiguous.
    slots=dict(zip(args,range(len(args))))
    for name in names[:-1]:
        if not lines or not (box:=BOX.fullmatch(lines.pop(0))) or box[1]!=name or int(box[2])>0x7fffffff:
            return
        slots[name]=-1-int(box[2])
    keep=[]
    while lines and (r:=INC.fullmatch(lines[0])):
        if r[2] not in args or len(keep)>=16:
            return
        keep.append(args.index(r[2])+(64 if r[1] else 0))
        lines.pop(0)
    if not lines:
        return
    alloc=lines.pop(0)
    if c:=CLOSURE.fullmatch(alloc):
        if c[1]!=ret[1] or c[2]==m[1] or len(c[2])>2047:
            return
        target=c[2]
        tag=int(c[3])
        fields=int(c[4])
        if not 0<=fields<tag<=16:
            return
    elif c:=CTOR.fullmatch(alloc):
        if c[1]!=ret[1]:
            return
        target=""
        tag=int(c[2])
        fields=int(c[3])
        if tag>243 or not 1<=fields<=64:
            return
    else:
        return
    if len(lines)!=fields:
        return
    values=[]
    for i,line in enumerate(lines):
        s=SET.fullmatch(line)
        if not s or s[1]!=("closure" if target else "ctor") or s[2]!=ret[1] or int(s[3])!=i or s[4] not in slots:
            return
        values.append(slots[s[4]])
    return m[1],len(args),target,tag,tuple(values),tuple(keep)


def entries(path,pin):
    require(digest(path.read_bytes())==pin,path)
    with path.open(encoding="ascii",newline="") as f:
        yield from csv.DictReader(f,delimiter="\t")


def survey(ir,index,leaf,calls,out):
    out.mkdir(parents=True)
    known={r["symbol"]:("leaf",int(r["number"])) for r in entries(leaf,LEAF)}
    callers=Counter()
    for r in entries(calls,CALLS):
        known[r["name"]]=("complete" if int(r["ends_in_leaf"]) else "wrapper",int(r["number"]))
        callers[r["target"]]+=1
    require(len(known)==217060,"earlier compilers")
    seen=Counter()
    signatures={}
    candidates=[]
    for mod,group,sym,c in walk(ir,index):
        seen[sym]+=1
        abi=signature(c)
        if abi:
            signatures[sym]=(abi[1],mod)
        if b"lean_alloc_closure" not in c and b"lean_alloc_ctor" not in c:
            continue
        plan=parse_make(c)
        if not plan:
            continue
        require(abi==(sym,plan[1]) and sym==plan[0].encode() and plan[0] not in known,(mod,plan))
        candidates.append((mod,group,plan,c))
    counts=Counter(examined=sum(seen.values()),grammar=len(candidates))
    require(counts["examined"]==517741,"input")
    cases=[]
    rejected=[]
    labels={p[0] for _,_,p,_ in candidates}
    targets=set()
    modules=set()
    for mod,group,plan,c in candidates:
        name,n,target,tag,values,keeps=plan
        if seen[name.encode()]!=1 or target and (seen[target.encode()]!=1 or signatures.get(target.encode(),(-1,))[0]!=tag):
            rejected.append(name)
            continue
        case="closure" if target else "ctor"
        link,row=known.get(target,("new" if target in labels else "external",-1)) if target else ("none",-1)
        counts[case]+=1
        counts[group]+=1
        counts["target_"+link]+=1
        counts["use_by_wrapper"]+=callers[name]
        counts["retain"]+=len(keeps)
        counts["boxes"]+=sum(x<0 for x in values)
        counts["stack_win"]+=any(x>=4 for x in values)
        counts["stack_elf"]+=any(x>=6 for x in values)
        counts["fields"]+=len(values)
        counts["max_fields"]=max(counts["max_fields"],len(values))
        counts["max_inputs"]=max(counts["max_inputs"],n)
        counts["max_keep"]=max(counts["max_keep"],len(keeps))
        counts["max_arity"]=max(counts["max_arity"],tag if target else 0)
        counts["max_tag"]=max(counts["max_tag"],tag if not target else 0)
        counts["max_box"]=max([counts["max_box"]]+[-1-x for x in values if x<0])
        if target:
            targets.add(target)
            counts["external_module"]+=signatures[target.encode()][1]!=mod
        modules.add((mod,group))
        cases.append(([len(cases),group,mod,name,n,case,target,tag,",".join(map(str,values)),
                       ",".join(map(str,keeps)),link,row,digest(c)],c))
    counts.update(selected=len(cases),targets=len(targets),modules=len(modules),rejected=len(rejected))
    print(dict(counts),"Rejected",rejected[:3],flush=True)
    save(out/"Stats.json",(json.dumps(counts,indent=2,sort_keys=True)+"\n").encode())
    with (out/"Make.tsv").open("x",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("number group module name arity kind target tag_or_arity fields retains link next c_sha256".split())
        w.writerows(row for row,c in cases)
    for i in range(0,len(cases),512):
        blob=b"".join(frame(c) for row,c in cases[i:i+512])
        save(out/f"C{i//512:03d}.batch",blob)
    print("PASS",len(cases),digest((out/"Make.tsv").read_bytes()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ["ir","index","leaf","calls","out"]:
        p.add_argument(k,type=Path)
    survey(**vars(p.parse_args()))
