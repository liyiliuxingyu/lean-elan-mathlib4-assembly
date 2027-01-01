#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Link the unmodified wrapper objects, GAS and optional C implementations to the same test host."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from groups_apply import groups,control,save,digest,require
from verify_apply import check
from inspect_apply import compare_gnu
from native import archive
from trace_apply import TRIALS, dispatch
from verify_apply import TOTAL

BLOCKS = (TOTAL+2047)//2048


def commands(elf):
    if elf:
        return ["-m","elf_x86_64","-static","--build-id=none","-z","noexecstack","-e","_start"], []
    return ["-m","i386pep","--subsystem","console:6.1","--major-os-version","6","--minor-os-version","1",
            "--stack","33554432,4194304","--no-insert-timestamp","--dynamicbase","--nxcompat",
            "--disable-high-entropy-va","-s","-e","win_start"], ["-lkernel32"]


def execute(inputs,objects,out,elf=False,prefix="",first=0,stop=BLOCKS,controls=(),only=False):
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
        inc, payload, success, calls, cold = dispatch(rows)
        save(d/"Events.bin",payload)
        save(d/"Plan.inc", inc)
        run(prefix+"as", "--64", *defines,"-I",d,"-o","Probe.o",
            Path(__file__).resolve().with_name("ApplyTest.s"))
        records = {"block":n,"functions":len(rows),"trials":len(rows)*TRIALS, "calls":calls, "cold":cold, "events":digest(payload),
                   "table":digest(inc),"original":digest(control(rows))}
        pairs = []
        if not only:
            for i,plan,c,b,a in rows:
                check(plan,elf,b,a)
            save(d/"Direct.a",archive([(plan[0],b) for i,plan,c,b,a in rows]))
            save(d/"Recovered.s",b"".join(a for i,plan,c,b,a in rows))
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
            result = run(exe, read=True)
            require(result == success,(n,k,result))
            records[k] = digest(exe.read_bytes())
            save(d/(k+".txt"),result)
        reports.append(records)
        print("PASS", n,len(rows),records.get("relocations",0),len(pairs),flush=True)
    require(len(reports)==stop-first,len(reports))
    save(out/"Results.json",(json.dumps(reports,sort_keys=True,indent=2)+"\n").encode())
    print("PASS",len(reports),sum(r["functions"] for r in reports),sum(r["trials"] for r in reports),
          sum(r.get("relocations",0) for r in reports),digest((out/"Results.json").read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ["inputs","objects","out"]:
        p.add_argument(k,type=Path)
    p.add_argument("--elf",action="store_true")
    p.add_argument("--prefix",default="")
    p.add_argument("--first",type=int,default=0)
    p.add_argument("--stop",type=int,default=BLOCKS)
    p.add_argument("--controls",nargs="*",type=Path,default=[])
    p.add_argument("--only",action="store_true")
    execute(**vars(p.parse_args()))
