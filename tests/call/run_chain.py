#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Execute end-to-end direct objects, recovered listings and optional C controls."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from run import commands,save,digest,require


def execute_chain(source,out,elf=False,prefix="",controls=(),runtime=None,only=False):
    source=source.resolve(strict=True)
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
        libs=["-L",runtime/"lib/lean","-lInit_shared","-lleanshared","-lleanshared_1",
              "-lleanshared_2","-lleanshared_3"]+libs
    def run(*args,read=False):
        r=subprocess.run(args,cwd=out,env=env if read else None,stdin=subprocess.DEVNULL,
                         capture_output=True,timeout=2400)
        require(not r.returncode and not r.stderr and (read or not r.stdout),
                (args,r.returncode,r.stdout[:129],r.stderr[:633]))
        return r.stdout
    inc=(source/"Plan.inc").read_bytes()
    require(digest(inc)=="d7be01769d1b263abb7c3fbf24d7615ed56b7c131c01bacaba4cb26ae6ab020b","plan")
    run(prefix+"as","--64",*defines,"-I",source,"-o","Probe.o",Path(__file__).resolve().with_name("ChainTest.s"))
    results={"plan":digest(inc),"functions":16058,"trials":80290 if runtime else 64232,
             "releaseSites":23115,"shared":bool(runtime),"verified":{}}
    options=[]
    if not only:
        run(prefix+"as","--64","-o","Recovered.o",source/"Chains.s")
        options.extend([("Direct",source/"Chains.a"),("Recovered",out/"Recovered.o")])
    for i,file in enumerate(controls):
        options.append(("Control"+str(i),file.resolve(strict=True)))
    require(options,"missing inputs")
    ok=b"PASS 16058 chains, "+(b"80290 calls including shared counts\n" if runtime else b"64232 calls without cold path\n")
    for k,obj in options:
        app=out/(k+("" if elf else ".exe"))
        run(prefix+"ld",*args,"-o",app,"Probe.o",obj,*libs)
        result=run(app,read=True)
        require(result==ok,(k,result))
        save(out/(k+".txt"),result)
        results["verified"][k]=[digest(obj.read_bytes()),digest(app.read_bytes())]
        print(k,result.decode().strip(),results["verified"][k][1],flush=True)
    save(out/"Results.json",(json.dumps(results,sort_keys=True,indent=2)+"\n").encode())


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ["source","out"]:
        p.add_argument(name,type=Path)
    p.add_argument("--prefix",default="")
    p.add_argument("--elf",action="store_true")
    p.add_argument("--only",action="store_true")
    p.add_argument("--controls",nargs="*",type=Path,default=[])
    p.add_argument("--runtime",type=Path)
    execute_chain(**vars(p.parse_args()))
