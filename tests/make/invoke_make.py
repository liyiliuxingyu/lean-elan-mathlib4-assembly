#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Invoke the complete callbacks supplied by the stage 161 and 160 libraries."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from groups_make import rows,callbacks
from collections import Counter
import csv
from verify_make import require,save,digest
from run_make import commands


def invoke_plan(inputs,chains):
    data=rows(inputs)
    local,called=callbacks(data)
    with (inputs/"Make.tsv").open(encoding="ascii",newline="") as f:
        meta=list(csv.DictReader(f,delimiter="\t"))
    inc=(chains/"Plan.inc").read_bytes()
    require(digest(inc)=="d7be01769d1b263abb7c3fbf24d7615ed56b7c131c01bacaba4cb26ae6ab020b","plan")
    tb=(chains/"Chains.tsv").read_bytes()
    require(digest(tb)=="b4a62b716883da23febdff9fdb19d773ccc33c001f6106be0e2b686d1ebde699","graph")
    targets={r["name"]:r for r in csv.DictReader(tb.decode("ascii").splitlines(),delimiter="\t")}
    record={}
    # Each stage 161 row supplies the independent expected argument,
    # constant, projection, retain information and destructor bit masks.
    for line in inc.decode("ascii").splitlines():
        if line.startswith(".equ entries,"):
            break
        if line.startswith(".quad l"):
            key=line[6:]
            record[key]=[]
        elif line.startswith((".byte ",".quad ",".zero ",".long ")):
            record[key].append(line)
    require(set(record)==set(targets) and len(record)==16058,"chains")
    lines=[".data",".balign 8","table:"]
    real=set()
    counts=Counter()
    for (i,p,*_),row in zip(data,meta,strict=True):
        name,n,target,total,fields,keep=p
        if target not in targets:
            require(row["link"]!="complete",row)
            continue
        dest=targets[target]
        require(row["link"]=="complete" and row["next"]==dest["number"],row)
        require(not keep and 1<=len(fields)<total<=4 and len(set(fields))==len(fields),p)
        require(all(0<=v<n<=64 for v in fields),p)
        plan=record[target]
        require(plan[-1]==".long "+row["next"]+",0",plan)
        extra=total-len(fields)
        lines.extend([".quad "+name,*plan[:-1],f".long {i},{total}",".quad "+target,
                      f".long {len(fields)},{extra}",".long "+",".join(map(str,fields)),
                      ".zero "+str(4*(4-len(fields)))])
        real.add(target)
        counts["functions"]+=1
        counts["depth"+dest["calls"]]+=1
        counts["apply"+str(extra)]+=1
        counts["curriedSteps"]+=extra
        counts["field" if dest["fields"] else "box" if dest["argument"]=="-1" else "input"]+=1
    counts["targets"]=len(real)
    require(counts["functions"]==298 and counts["targets"]==75,counts)
    lines.extend([".equ entries,298","success:",".ifdef REAL_RUNTIME",
                  '    .ascii "PASS 298 closures, 2086 calls via Lean runtime\\n"',".else",
                  '    .ascii "PASS 298 closures, 1192 calls through actual code pointers\\n"',
                  ".endif",".equ success_size,.-success",".text"])
    # Other factory definitions may share a translation unit. Their
    # untested references must never be reached during the invocation.
    for name in sorted(set(called)-set(local)-real):
        lines.extend([".globl "+name,name+":","    ud2"])
    return ("\n".join(lines)+"\n").encode(),counts


def invoke(inputs,objects,chains,out,elf=False,prefix="",controls=(),runtime=None,crt=None):
    source=Path(__file__).resolve().parent
    out=out.resolve()
    out.mkdir(parents=True)
    args,libs=commands(elf)
    env=os.environ.copy()
    defines=[] if elf else ["--defsym","WIN64=1"]
    if runtime:
        require(not elf, "shared runtime test is Windows-only")
        runtime=runtime.resolve(strict=True)
        defines.extend(["--defsym","REAL_RUNTIME=1"])
        env["PATH"]=str(runtime/"bin")+os.pathsep+env["PATH"]
        require(not controls or crt is not None, "supply the matching UCRT import library via --crt")
        libs=["-L",runtime/"lib/lean","-lInit_shared","-lleanshared","-lleanshared_1",
              "-lleanshared_2","-lleanshared_3"]+libs+([crt.resolve(strict=True)] if controls else [])
    def run(*args,read=False):
        r=subprocess.run(args,cwd=out,env=env if read else None,stdin=subprocess.DEVNULL,
                         capture_output=True,timeout=2400)
        require(not r.returncode and not r.stderr and (read or not r.stdout),
                (args,r.returncode,r.stdout[:129],r.stderr[:633]))
        return r.stdout
    inc,counts=invoke_plan(inputs,chains)
    save(out/"Plan.inc",inc)
    run(prefix+"as","--64",*defines,"-I",out,"-o","Probe.o",source/"Invoke.s")
    results={"table":digest(inc),**counts,"trials":2086 if runtime else 1192,
             "shared":bool(runtime),"verified":{}}
    require(digest((chains/"Chains.a").read_bytes())==(
        "bb7e3d213f3dddfe16da2f2010849177cd1e4ec41c3a23f5d60ff60bc3de5297" if elf else
        "dcdfe92bc3ec074349a4c6853ac881b9cc2f5e969a1089b87382d5aacf1cc1cd"),"chains")
    run(prefix+"as","--64","-o","Chains.o",chains/"Chains.s")
    checked=json.loads((objects/"Results.json").read_bytes())
    require(checked["functions"]==10758 and checked["relocations"]==21516,"factory results")
    direct=[objects/"Direct.a"]
    rebuilt=[objects/f"Group{i}.o" for i in (1,2)]
    for k,objs in (("Direct",direct),("Recovered",rebuilt)):
        require([digest(x.read_bytes()) for x in objs]==checked["verified"][k][0],k)
    options=[("Direct",direct+[chains/"Chains.a"]),("Recovered",rebuilt+[out/"Chains.o"])]
    require(len(controls)%2==0,"each C control needs both translation units")
    for j in range(len(controls)//2):
        options.append(("Control"+str(j),[p.resolve(strict=True) for p in controls[2*j:2*j+2]]))
    ok=b"PASS 298 closures, "+(b"2086 calls via Lean runtime\n" if runtime else b"1192 calls through actual code pointers\n")
    for k,files in options:
        app=out/(k+("" if elf else ".exe"))
        run(prefix+"ld",*args,"-o",app,"Probe.o",*files,*libs)
        result=run(app,read=True)
        require(result==ok,(k,result))
        save(out/(k+".txt"),result)
        results["verified"][k]=[[digest(obj.read_bytes()) for obj in files],digest(app.read_bytes())]
        print(k,result.decode().strip(),results["verified"][k][1],flush=True)
    save(out/"Results.json",(json.dumps(results,sort_keys=True,indent=2)+"\n").encode())


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ["inputs","objects","chains","out"]:
        p.add_argument(name,type=Path)
    p.add_argument("--prefix",default="")
    p.add_argument("--elf",action="store_true")
    p.add_argument("--controls",nargs="*",type=Path,default=[])
    p.add_argument("--runtime",type=Path)
    p.add_argument("--crt",type=Path)
    invoke(**vars(p.parse_args()))
