#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Link the module graph from the unmodified compiler outputs and verify visible events."""
import argparse
import json
from collections import Counter
from pathlib import Path
import subprocess
from groups_init import combined, groups, save, digest, require
from verify_init import check
from run_init import commands
from native import archive

ROOT = "initialize_mathlib_Mathlib"


def oracle(plans):
    ids={k:i for i,k in enumerate(sorted({t for p in plans.values() for t in p[3]}-set(plans)),16)}
    visited=set()
    outside=[]
    events=[]
    positions=[]
    totals=Counter()
    order=[]
    def walk(name):
        if name not in plans:
            events.append(ids[name])
            positions.append(len(events))
            outside.append(name)
            return False
        if name not in visited:
            visited.add(name)
            order.append(name)
            _,k,boot,children=plans[name]
            if boot:
                events.append(boot)
            totals["edges"]+=len(children)
            totals["tail_entries"]+=int(not k and not boot)
            for child in children:
                if walk(child):
                    events.append(5)
        # Even a guard hit allocates and returns a fresh success value.
        events.extend([3,4])
        return True
    walk(ROOT)
    require(len(visited)==32448 and len(set(outside))==2178 and totals["edges"]==143174,totals)
    cutoffs=[len(events),positions[0],positions[len(positions)//2],positions[-1]]
    totals.update(visited=len(visited),external=len(set(outside)),external_calls=len(outside),
                  allocations=events.count(4),releases=events.count(5),events=len(events),
                  basic_startup=events.count(2),startup=events.count(1))
    require(totals["allocations"]==totals["releases"]+1 and
            totals["allocations"]+len(outside)==totals["edges"]+1,"reference accounting")
    line=f"PASS {len(visited)} initializers, {totals['edges']} dependency calls, {len(set(outside))} controlled targets"
    code=[".data",".balign 8","cutoffs:",".long "+",".join(map(str,cutoffs)),
          "success:",f'.ascii "{line}\\n"',".equ success_size,.-success",".balign 8","trace:"]
    for i in range(0,len(events),56):
        code.append(".long "+",".join(map(str,events[i:i+56])))
    code.append(".text")
    for k,t in ids.items():
        code+=[f".globl {k}",k+":",f"    mov r10d, {t}","    jmp .Loutside"]
    report=dict(counts=totals,cutoffs=cutoffs,failures=[outside[i] for i in (0,len(outside)//2,-1)])
    return ("\n".join(code)+"\n").encode(),(line+"\n").encode(),order,outside,report


def execute(inputs,objects,out,elf=False,prefix="",controls=()):
    out=out.resolve()
    out.mkdir(parents=True)
    opts,libs=commands(elf)
    if not elf:
        libs.append("-lshell32")
    def run(*cmd,read=False):
        p=subprocess.run(cmd,cwd=out,stdin=subprocess.DEVNULL,capture_output=True,timeout=3600)
        require(p.returncode==0 and not p.stderr and (read or not p.stdout),
                (cmd[:12],p.returncode,p.stdout[:188],p.stderr[:890]))
        return p.stdout
    direct=[]
    recovered=[]
    plans={}
    cc=[[] for _ in controls]
    for n,rows in groups(inputs,objects,elf):
        for i,plan,c,b,s in rows:
            check(plan,elf,b,s)
            plans[plan[0]]=plan
        key=f"Group{n:02d}"
        save(out/(key+".a"),archive([(p[0],o)for _,p,_,o,_ in rows]))
        direct.append(key+".a")
        save(out/(key+".s"),combined(rows))
        run(prefix+"as","--64","-o",key+".o",key+".s")
        recovered.append(key+".o")
        for j,root in enumerate(controls):
            cc[j].append((root/f"Block{n:02d}.o").resolve(strict=True))
        print("PASS group",n,len(rows),flush=True)
    src,line,order,external,report=oracle(plans)
    save(out/"Graph.inc",src)
    save(out/"Visit.txt",("\n".join(order)+"\n").encode())
    save(out/"Calls.txt",("\n".join(external)+"\n").encode())
    report["oracle"]=digest(src)
    report["programs"]={}
    defines=[] if elf else ["--defsym","WIN64=1"]
    run(prefix+"as","--64",*defines,"-I",out,"-o","Probe.o",Path(__file__).with_name("GraphTest.s").resolve())
    variants=[("Direct",["--whole-archive",*direct,"--no-whole-archive"]),("Recovered",recovered)]
    variants.extend((f"Control{i}",items) for i,items in enumerate(cc))
    for name,files in variants:
        exe=out/(name+("" if elf else ".exe"))
        run(prefix+"ld",*opts,"-o",exe,"Probe.o",*files,*libs)
        reports=[]
        for scenario in range(4):
            data=run(exe,str(scenario),read=True)
            require(data==line,(name,scenario,data[:164]))
            reports.append(data)
        for args in [[],["4"],["01"],["a3"],["0","1"],[""]]:
            failure=subprocess.run([exe,*args],cwd=out,capture_output=True,timeout=30)
            require(failure.returncode==2 and failure.stdout.startswith(b"Usage:") and not failure.stderr,args)
        if not elf:
            for suffix in [' 0  ', ' "1"\t']:
                r=subprocess.run('"'+str(exe)+'"'+suffix,cwd=out,capture_output=True,timeout=30)
                require(r.returncode==0 and r.stdout==line and not r.stderr,suffix)
        report["programs"][name]=digest(exe.read_bytes())
        save(out/(name+".txt"),b"".join(reports))
        print("PASS",name,report["programs"][name],flush=True)
    save(out/"Results.json",(json.dumps(report,sort_keys=True,indent=2)+"\n").encode())
    print("PASS",dict(report["counts"]),digest((out/"Results.json").read_bytes()))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ["inputs","objects","out"]:
        parser.add_argument(key,type=Path)
    parser.add_argument("--elf",action="store_true")
    parser.add_argument("--controls",nargs="+",type=Path,default=[])
    parser.add_argument("--prefix",default="")
    execute(**vars(parser.parse_args()))
