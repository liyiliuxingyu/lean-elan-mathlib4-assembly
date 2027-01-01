#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Link the unmodified module initializer objects, GAS and optional C implementations to the same test host."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from groups_init import groups,targets,control,combined,save,digest,require
from verify_init import check
from inspect_init import compare_gnu
from native import archive


def dispatch(rows):
    keys = {k:i for i,k in enumerate(targets(rows))}
    table = [".data",".balign 8","table:"]
    edges = []
    for i,(name,kind,boot,calls),_,_,_ in rows:
        table += [f".quad {name}, ids{i}",f".long {len(calls)}",
                  f".byte {boot}, {(i*31+129)%256}, 0, 0",f".long {i},0"]
        edges.append(f"ids{i}:")
        for offset in range(0,len(calls),48):
            edges.append(".long "+",".join(str(keys[t]) for t in calls[offset:offset+48]))
    line = f"PASS {len(rows)} initializers, {sum(len(r[1][3]) for r in rows)} ordered dependencies"
    lines = table+edges+[f".equ entries,{len(rows)}","success:",f'.ascii "{line}\\n"',
                         ".equ success_size,.-success",".text"]
    for name,i in keys.items():
        lines += [f".globl {name}",name+":",f"    mov r10d, {i}","    jmp .Ltarget"]
    return ("\n".join(lines)+"\n").encode(),(line+"\n").encode()


def commands(elf):
    if elf:
        return ["-m","elf_x86_64","-static","--build-id=none","-z","noexecstack","-e","_start"], []
    return ["-m","i386pep","--subsystem","console:6.1","--major-os-version","6","--minor-os-version","1",
            "--stack","33554432,4194304","--no-insert-timestamp","--dynamicbase","--nxcompat",
            "--disable-high-entropy-va","-s","-e","win_start"], ["-lkernel32"]


def execute(inputs,objects,out,elf=False,prefix="",first=0,stop=24,controls=(),only=False):
    out = out.resolve()
    out.mkdir(parents=True)
    args,libs = commands(elf)
    defines=[] if elf else ["--defsym","WIN64=1"]
    env=os.environ.copy()
    reports = []
    for n,rows in groups(inputs, None if only else objects, elf):
        if n < first:
            continue
        if n >= stop:
            break
        d = out/f"Block{n:02d}"
        d.mkdir()
        def run(*args, read=False):
            p = subprocess.run(args,cwd=d,env=env if read else None,stdin=subprocess.DEVNULL,capture_output=True,timeout=1200)
            require(p.returncode == 0 and not p.stderr and (read or not p.stdout), (n,args,p.returncode,p.stdout[:128],p.stderr[:322]))
            return p.stdout
        inc, success = dispatch(rows)
        save(d/"Plan.inc", inc)
        run(prefix+"as", "--64", *defines,"-I",d,"-o","Probe.o",
            Path(__file__).resolve().with_name("InitTest.s"))
        records = {"block":n,"functions":len(rows),"trials":len(rows)*10,"table":digest(inc),"original":digest(control(rows))}
        pairs = []
        if not only:
            for i,plan,c,b,a in rows:
                check(plan,elf,b,a)
            save(d/"Direct.a",archive([(plan[0],b) for i,plan,c,b,a in rows]))
            save(d/"Recovered.s",combined(rows))
            run(prefix+"as","--64","-o","Recovered.o","Recovered.s")
            refs = compare_gnu(rows,(d/"Recovered.o").read_bytes(),elf)
            records.update(relocations=refs,archive=digest((d/"Direct.a").read_bytes()),source=digest((d/"Recovered.s").read_bytes()))
            pairs = [("Direct","Direct.a"),("Recovered","Recovered.o")]
        for j,p in enumerate(controls):
            obj = p.resolve(strict=True)/f"Block{n:02d}.o"
            records["C"+str(j)] = digest(obj.read_bytes())
            pairs.append(("Control"+str(j),obj))
        require(pairs,n)
        for k,obj in pairs:
            exe = d/(k + ("" if elf else ".exe"))
            run(prefix+"ld",*args,"-o",exe,"Probe.o",obj,*libs)
            result = b"".join(run(exe,str(i),read=True) for i in range(5))
            require(result == success*5,(n,k,result[:300]))
            records[k] = digest(exe.read_bytes())
            save(d/(k+".txt"),result)
        reports.append(records)
        print("PASS", n,len(rows),records.get("relocations",0),len(pairs),flush=True)
    require(len(reports)==stop-first,len(reports))
    save(out/"Results.json",(json.dumps(reports,sort_keys=True,indent=2)+"\n").encode())
    print("PASS",len(reports),sum(r["functions"] for r in reports),sum(r["trials"] for r in reports),
          sum(r.get("relocations",0) for r in reports),digest((out/"Results.json").read_bytes()))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ("inputs","objects","out"):
        cli.add_argument(k,type=Path)
    cli.add_argument("--prefix",default="")
    cli.add_argument("--elf",action="store_true")
    cli.add_argument("--first",type=int,default=0)
    cli.add_argument("--stop",type=int,default=24)
    cli.add_argument("--controls",type=Path,nargs="+",default=())
    cli.add_argument("--only",action="store_true")
    execute(**vars(cli.parse_args()))
