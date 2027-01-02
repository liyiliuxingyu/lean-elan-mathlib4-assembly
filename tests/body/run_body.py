#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the direct objects, their GNU as reconstruction and optional C controls."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
from cases_body import digest,save,require,COUNT,BATCHES
from groups_body import groups,objects,control,TRIALS,BLOCKS
from model_body import dispatch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"leaf"))
from native import archive


def commands(elf):
    if elf:
        return ["-m","elf_x86_64","-static","-s","--build-id=none","-z","noexecstack","-e","_start"], []
    return ["-m","i386pep","--subsystem","console:6.1","--major-os-version","6","--minor-os-version","1",
            "--stack","33554432,4194304","--no-insert-timestamp","--dynamicbase","--nxcompat",
            "--disable-high-entropy-va","-s","-e","win_start"], ["-lkernel32"]


def execute(inputs,compiled,out,elf=False,prefix="",first=0,stop=BLOCKS,cc=(),include=None,limit=BATCHES):
    require(0<=first<stop<=BLOCKS and 0<limit<=BATCHES,(first,stop,limit))
    out=out.resolve()
    out.mkdir(parents=True)
    template=Path(__file__).with_name("BodyTest.s").read_bytes()
    fmt="elf" if elf else "coff"
    pairs=objects(compiled,fmt,limit)
    require(len(pairs)==min(COUNT,limit*512),len(pairs))
    args,libs=commands(elf)
    defs=[] if elf else ["--defsym","WIN64=1"]
    if cc:
        include=include.resolve(strict=True)
    reports=[]
    stats=Counter()
    for i,block in enumerate(groups(inputs)):
        if not first<=i<stop:
            continue
        rows=[r for r in block if r[0]<len(pairs)]
        require(rows,i)
        d=out/f"Block{i:03d}"
        d.mkdir()
        def run(*argv,feed=b"",expected=b""):
            p=subprocess.run(argv,cwd=d,capture_output=True,input=feed,timeout=1800)
            require(p.returncode==0 and not p.stderr and p.stdout==expected,
                    (i,argv,p.returncode,p.stdout[:200],p.stderr[:1024]))
        inc,success,counts=dispatch(rows)
        source=control(rows)
        stats.update(counts)
        lib=archive([(r[3],pairs[r[0]][0]) for r in rows])
        listing=b"".join(pairs[r[0]][1] for r in rows)
        rec=dict(index=i,functions=len(rows),counts=counts,table=digest(inc),original=digest(source),
                 archive=digest(lib),listing=digest(listing),output=success.decode().strip())
        save(d/"Direct.a",lib)
        run(prefix+"as","--64",*defs,"-o","Probe.o","-",feed=template.replace(b'.include "Plan.inc"',inc))
        run(prefix+"as","--64","-o","Recovered.o","-",feed=listing)
        variants=[("Direct","Direct.a"),("Recovered","Recovered.o")]
        for j,compiler in enumerate(cc):
            name="Control"+str(j)
            obj=name+".o"
            run(compiler,"-x","c","-std=c11","-O2","-DNDEBUG","-fno-ident",
                "-fno-asynchronous-unwind-tables","-fno-unwind-tables","-I",include,
                "-c","-","-o",obj,feed=source)
            rec["C"+str(j)]=digest((d/obj).read_bytes())
            variants.append((name,obj))
        for key,obj in variants:
            exe=d/(key+("" if elf else ".exe"))
            run(prefix+"ld",*args,"-o",exe,"Probe.o",obj,*libs)
            run(exe,expected=success)
            rec[key]=digest(exe.read_bytes())
        reports.append(rec)
        print("PASS",i,len(variants),*success.decode().strip().split()[1:],flush=True)
    require(len(reports)==stop-first,len(reports))
    if first==0 and stop==BLOCKS and limit==BATCHES:
        require(stats["trials"]==TRIALS*COUNT,stats)
    data=dict(format=fmt,counts=stats,blocks=reports,variants=len(variants))
    report=(json.dumps(data,sort_keys=True,indent=2)+"\n").encode()
    save(out/"Results.json",report)
    print("PASS",fmt,len(reports),dict(stats),digest(report),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("inputs","compiled","out"):
        p.add_argument(name,type=Path)
    p.add_argument("--elf",action="store_true")
    p.add_argument("--prefix",default="")
    p.add_argument("--first",type=int,default=0)
    p.add_argument("--stop",type=int,default=BLOCKS)
    p.add_argument("--cc",action="append",default=[])
    p.add_argument("--include",type=Path)
    p.add_argument("--limit",type=int,default=BATCHES)
    execute(**vars(p.parse_args()))
