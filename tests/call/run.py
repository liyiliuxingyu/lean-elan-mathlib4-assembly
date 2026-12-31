#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Link the unmodified wrapper objects, GAS and optional C implementations to the same test host."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from groups import groups,calls,control,save,digest,require
from verify_call import check
from inspect_gas import compare_gnu
from native import archive


def dispatch(rows):
    targets = calls(rows)
    table = {t:i for i,t in enumerate(targets)}
    lines = [".data",".balign 8","table:"]
    for n,plan,_,_,_ in rows:
        name, argc, sym, slots, releases = plan
        lines.extend([f".quad {name}", f".long {table[sym]}", f".byte {len(slots)},{len(releases)}", ".short 0"])
        for indices in [slots,releases]:
            if indices:
                lines.append(".byte " + ",".join(map(str,indices)))
            if len(indices) < 64:
                lines.append(".zero "+str(64-len(indices)))
        lines.append(f".long {n},0")
    line = f"PASS {len(rows)} wrappers, {6*len(rows)} ABI trials"
    lines.extend([f".equ entries,{len(rows)}","success:",f'.ascii "{line}\\n"',".equ success_size,.-success",".text"])
    for t, index in table.items():
        lines.extend([f".globl {t}", t+":", f"    mov r10d, {index}", "    jmp .Ltarget"])
    return ("\n".join(lines)+"\n").encode(), (line+"\n").encode()


def commands(elf):
    if elf:
        return ["-m","elf_x86_64","-static","--build-id=none","-z","noexecstack","-e","_start"], []
    return ["-m","i386pep","--subsystem","console:6.1","--major-os-version","6","--minor-os-version","1",
            "--stack","33554432,4194304","--no-insert-timestamp","--dynamicbase","--nxcompat",
            "--disable-high-entropy-va","-s","-e","win_start"], ["-lkernel32"]


def execute(inputs,objects,out,elf=False,prefix="",first=0,stop=50,controls=(),only=False):
    out = out.resolve()
    out.mkdir(parents=True)
    args,libs = commands(elf)
    reports = []
    for n,rows in groups(inputs, None if only else objects, elf):
        if n < first:
            continue
        if n >= stop:
            break
        d = out/f"Block{n:02d}"
        d.mkdir()
        def run(*args, read=False):
            p = subprocess.run(args,cwd=d,stdin=subprocess.DEVNULL,capture_output=True,timeout=1200)
            require(p.returncode == 0 and not p.stderr and (read or not p.stdout), (n,args,p.returncode,p.stdout[:128],p.stderr[:322]))
            return p.stdout
        inc, success = dispatch(rows)
        save(d/"Plan.inc", inc)
        run(prefix+"as", "--64", *([] if elf else ["--defsym","WIN64=1"]),"-I",d,"-o","Probe.o",
            Path(__file__).resolve().with_name("Calls.s"))
        records = {"block":n,"functions":len(rows),"trials":len(rows)*6,"table":digest(inc),"original":digest(control(rows))}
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
    p.add_argument("--stop",type=int,default=50)
    p.add_argument("--controls",nargs="*",type=Path,default=[])
    p.add_argument("--only",action="store_true")
    execute(**vars(p.parse_args()))
