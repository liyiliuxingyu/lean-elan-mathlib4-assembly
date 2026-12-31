#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Create and execute all constructor and closure checks on x86-64."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from groups_make import rows,partition,original,table,archive
from verify_make import require,save,digest
from inspect_make import compare_gnu


def commands(elf):
    if elf:
        return ["-m","elf_x86_64","-static","--build-id=none","-z","noexecstack","-e","_start"], []
    return ["-m","i386pep","--subsystem","console:6.1","--major-os-version","6","--minor-os-version","1",
            "--stack","33554432,4194304","--no-insert-timestamp","--dynamicbase","--nxcompat",
            "--disable-high-entropy-va","-s","-e","win_start"], ["-lkernel32"]


def execute_make(inputs,objects,out,elf=False,prefix="",controls=(),runtime=None,crt=None):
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
    data=rows(inputs,objects,elf)
    inc=table(data)
    save(out/"Plan.inc",inc)
    run(prefix+"as","--64",*defines,"-I",out,"-o","Probe.o",source/"MakeTest.s")
    results={"table":digest(inc),"functions":len(data),"trials":len(data)*(7 if runtime else 6),
             "shared":bool(runtime),"verified":{},"source":digest(original(data))}
    save(out/"Direct.a",archive([(plan[0],o) for i,plan,c,o,s in data]))
    recovered=[]
    relocations=0
    for depth,items in partition(data):
        f="Group"+str(depth)
        save(out/(f+".s"),b"".join(s for i,p,c,o,s in items))
        run(prefix+"as","--64","-o",f+".o",f+".s")
        relocations+=compare_gnu(items,(out/(f+".o")).read_bytes(),elf)
        recovered.append(out/(f+".o"))
    results["relocations"]=relocations
    require(relocations==21516,relocations)
    print("PASS",relocations,"relocations",len(recovered),"groups",flush=True)
    options=[("Direct",[out/"Direct.a"]),("Recovered",recovered)]
    for j,path in enumerate(controls):
        options.append(("Control"+str(j),[path.resolve(strict=True)]))
    ok=f"PASS {len(data)} outputs, {results['trials']} checks with ".encode()+(b"runtime\n" if runtime else b"control allocator\n")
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
    for name in ["inputs","objects","out"]:
        p.add_argument(name,type=Path)
    p.add_argument("--prefix",default="")
    p.add_argument("--elf",action="store_true")
    p.add_argument("--controls",nargs="*",type=Path,default=[])
    p.add_argument("--runtime",type=Path)
    p.add_argument("--crt",type=Path)
    execute_make(**vars(p.parse_args()))
