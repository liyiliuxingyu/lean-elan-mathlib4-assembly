#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check exactly which closure wrappers reached a final PE/ELF and their call sites."""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
import re
from struct import pack_into,unpack_from
import sys
from call_sites import validate_calls
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tests/nativeapply"))
from verify_native import read_map,static_elf,image,digest,require,groups,save,TOTAL
from verify_apply import check,recipe

TARGET=b"lp_mathlib_translate___redArg"
ROW=3290


def selected(path,elf,wanted):
    """Read input section boundaries as well as each resolved symbol."""
    symbols={}
    parts=defaultdict(dict)
    label=4 if elf else 3
    pat=re.compile(rb"\bA([0-9]{5})\.o\)?:\((\.[a-z]+)\)$")
    with path.open("rb") as f:
        for line in f:
            require(b"__retired_leanasm_" not in line,"retired symbol in image")
            if b"A0" in line and b".o" in line and b":(" in line:
                match=pat.search(line.rstrip())
                if match:
                    i=int(match[1])
                    section=match[2]
                    h=line.split(None,label)
                    require(i<TOTAL and section not in parts[i],("duplicate section",i,section))
                    parts[i][section]=int(h[0],16),int(h[2 if elf else 1],16)
            if not any(v in line for v in (b" l_",b" lp_",b" lean_")):
                continue
            w=line.split(None,label)
            if len(w)<=label:
                continue
            key=w[-1].strip()
            if key in wanted:
                addr=int(w[0],16)
                require(symbols.setdefault(key,addr)==addr,("conflicting symbol",key))
    return parts,symbols


def relocate(get,addr,body,fixes,loc):
    code=bytearray(body)
    for off,key in fixes:
        require(code[off-1:off+4]==b"\xe8\0\0\0\0","call placeholder")
        dst=loc[key.encode()]
        get(dst,1,1)
        pack_into("<i",code,off,dst-(addr+off+4))
    require(get(addr,len(code),1)==code,("linked instructions",hex(addr)))
    return digest(code)


def verify(exe,layout,inputs,objects,out,mode,driver=None,elf=False):
    stand=mode=="standalone"
    shift=mode=="shift" or stand
    require(bool(driver)==shift,"expected a caller object for the translation program")
    caller=b"asm_shift_pair" if stand else b"l_evaluatePair"
    raw=exe.read_bytes()
    get,pdata=static_elf(raw) if elf and stand else image(raw,elf)
    rows=[r for _,batch in groups(inputs,objects,elf) for r in batch]
    require(len(rows)==TOTAL and rows[ROW][1][0].encode()==TARGET,"row identity")
    names={p[0].encode() for _,p,c,b,s in rows}
    require(len(names)==TOTAL,"function names")
    counts=Counter()
    if stand:
        base=0 if elf else unpack_from("<Q",raw,unpack_from("<I",raw,60)[0]+48)[0]
        direct={key.encode() for off,key in recipe(rows[ROW][1],elf)[1]}
        loc,_=read_map(layout,base,{caller,TARGET}|direct)
        parts={ROW:None}
    else:
        calls={key.encode() for _,p,c,b,s in rows for off,key in recipe(p,elf)[1]}
        parts,loc=selected(layout,elf,names|calls|{caller})
        require(mode!="basic" or not elf,"basic is the Windows studio sample")
        expected={"basic":1746,"dispatch":TOTAL,"mathlib":987 if elf else 5885,"shift":988 if elf else 5886}
        require(len(parts)==expected[mode],("retained function count",mode,len(parts)))
        require({rows[i][1][0].encode() for i in parts}==names&loc.keys(),"definitions outside archive")
        require((ROW in parts)==(mode in ("shift","dispatch")),"translation inclusion")
    report={}
    addresses=[]
    lines=["number\tname\taddress\tlength\tcalls\tsha256\n"]
    for i in sorted(parts):
        _,plan,c,blob,listing=rows[i]
        check(plan,elf,blob,listing)
        body,fixes=recipe(plan,elf)
        key=plan[0].encode()
        addr=loc[key]
        if not stand:
            unit=parts[i]
            require(unit[b".text"]==(addr,len(body)),("source object",i))
            require(set(unit)==({b".text"} if elf else {b".text",b".xdata",b".pdata"}),("sections",i))
        sha=relocate(get,addr,body,fixes,loc)
        if not elf:
            end,x=pdata[addr]
            require(end==addr+len(body) and get(x,8,0)==bytes.fromhex("0107020007014700"),("unwind",i))
            if not stand:
                require(unit[b".xdata"]==(x,8) and unit[b".pdata"][1]==12,"COFF association")
                require(unpack_from("<III",get(unit[b".pdata"][0],12,0))==(addr,end,x),"PE unwind record")
            counts["unwind"]+=1
        addresses.append((addr,addr+len(body)))
        counts.update(functions=1,bytes=len(body),calls=len(fixes))
        lines.append(f"{i}\t{plan[0]}\t{addr:x}\t{len(body)}\t{len(fixes)}\t{sha}\n")
        if i==ROW:
            report["translate"]=dict(number=i,address=hex(addr),length=len(body),sha256=sha,
                destinations={key:hex(loc[key.encode()]) for pos,key in fixes})
    addresses.sort()
    require(all(a[1]<=b[0] for a,b in zip(addresses,addresses[1:])),"overlapping code")
    if shift:
        source=driver.read_bytes()
        sites=validate_calls(source,elf,caller,TARGET,loc,get,1 if stand else 2)
        report["caller"]=dict(name=caller.decode(),address=hex(loc[caller]),object=digest(source),sites=sites)
    report.update(counts=dict(counts),image=digest(raw),format="elf" if elf else "coff",
                  ids=digest("".join(f"{i}\n" for i in sorted(parts)).encode()),mode=mode)
    out.mkdir(parents=True)
    save(out/"Retained.tsv","".join(lines).encode())
    save(out/"Results.json",(json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    print("PASS",report)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for item in ("exe","layout","inputs","objects","out"):
        p.add_argument(item,type=Path)
    p.add_argument("--mode",choices=["basic","mathlib","shift","standalone","dispatch"],required=True)
    p.add_argument("--driver",type=Path)
    p.add_argument("--elf",action="store_true")
    verify(**vars(p.parse_args()))
