#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the four closed paths into actual stage 162 constructor code."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from run_mix import commands
from cases_mix import digest, rows, require, save
from cases_call import unpack
from native import archive

IDS = [35635,35636,35674,35675]
RESULT = b"PASS 4 paths, 4096 constructor results\n"


def export(inputs, objects, make, makeout, out, elf):
    dest="elf" if elf else "coff"
    paths=[(make,makeout,[1319,1339]),(inputs,objects,IDS)]
    functions=[]
    labels=[]
    original=[b"#include <lean/lean.h>\n"]
    names=[]
    tables=[]
    for kind,(base,where,numbers) in enumerate(paths):
        rec={int(r["number"]):r for r in rows(base/("Mix.tsv" if kind else "Make.tsv"))
             if int(r["number"]) in numbers}
        tables.append(rec)
        for i in numbers:
            n,j=divmod(i,512)
            item=rec[i]
            body=list(unpack((base/f"C{n:03d}.batch").read_bytes()))[j]
            require(digest(body)==item["c_sha256"],i)
            original.extend((body,b"\n"))
            name=item["name"]
            if where:
                code=list(unpack((where/f"{dest}{n:03d}.obj").read_bytes()))[j]
                asm=list(unpack((where/f"{dest}{n:03d}.asm").read_bytes()))[j]
                functions.append((name,code,asm))
            if kind:
                labels.append(f".quad {name}")
            names.append(name)
    def byname(row):
        return row["name"]
    for j,k in enumerate([1319,1339]):
        ctor=tables[0][k]
        caller,box=[tables[1][i] for i in IDS[2*j:2*j+2]]
        require((ctor["kind"],ctor["fields"],ctor["tag_or_arity"])==("ctor","-1","0"),k)
        require(caller["target"]==byname(ctor) and box["target"]==byname(caller),k)
        require(caller["signature"]=="ooboooo" and box["signature"]=="oooooooo", k)
        require(box["drops"]=="5,36,3,34,32" and box["early"]=="33",k)
    plan=(".data\n.balign 8\ntable:\n"+"\n".join(labels)+"\n").encode()
    save(out/"Live.inc",plan)
    save(out/"Control.c",b"".join(original))
    if functions:
        save(out/"Direct.a",archive([(name,o) for name,o,s in functions]))
        save(out/"Recovered.s",b"".join(s for name,o,s in functions))
    return names


def main(inputs,objects,make,makeout,out,elf=False,prefix="",controls=(),runtime=None,crt=None,prepare=False):
    out=out.resolve()
    out.mkdir(parents=True)
    names=export(inputs,None if prepare else objects,make,None if prepare else makeout,out,elf)
    if prepare:
        print("PASS",len(names),digest((out/"Control.c").read_bytes()))
        return
    args,libs=commands(elf)
    env=os.environ.copy()
    defines=[] if elf else ["--defsym","WIN64=1"]
    if runtime:
        require(not elf and (not controls or crt),"runtime and UCRT")
        runtime=runtime.resolve(strict=True)
        env["PATH"]=str(runtime/"bin")+os.pathsep+env["PATH"]
        defines+=["--defsym","REAL_RUNTIME=1"]
        libs=["-L",runtime/"lib/lean","-lInit_shared","-lleanshared","-lleanshared_1",
              "-lleanshared_2","-lleanshared_3"]+libs+([crt.resolve(strict=True)] if controls else [])
    def run(*args,read=False):
        p=subprocess.run(args,cwd=out,env=env if read else None,stdin=subprocess.DEVNULL,
                         capture_output=True,timeout=900)
        require(p.returncode==0 and not p.stderr and (read or not p.stdout),
                (args,p.returncode,p.stdout[:170],p.stderr[:512]))
        return p.stdout
    run(prefix+"as","--64",*defines,"-I",out,"-o","Probe.o",Path(__file__).resolve().with_name("Live.s"))
    run(prefix+"as","--64","-o","Recovered.o","Recovered.s")
    pairs=[("Direct","Direct.a"),("Recovered","Recovered.o")]
    pairs+=[(f"Control{i}",p.resolve(strict=True))for i,p in enumerate(controls)]
    results={"functions":names,"checks_per_build":4096,"shared":bool(runtime),
             "original":digest((out/"Control.c").read_bytes()),"verified":{}}
    for key,obj in pairs:
        exe=out/(key+("" if elf else ".exe"))
        run(prefix+"ld",*args,"-o",exe,"Probe.o",obj,*libs)
        report=run(exe,read=True)
        require(report==RESULT,(key,report))
        save(out/(key+".txt"),report)
        results["verified"][key]=digest(exe.read_bytes())
        print("PASS",key,results["verified"][key],flush=True)
    save(out/"Results.json",(json.dumps(results,sort_keys=True,indent=2)+"\n").encode())


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ["inputs","objects","make","makeout","out"]:
        parser.add_argument(key,type=Path)
    parser.add_argument("--prefix",default="")
    parser.add_argument("--elf",action="store_true")
    parser.add_argument("--prepare",action="store_true")
    parser.add_argument("--runtime",type=Path)
    parser.add_argument("--controls",nargs="*",type=Path,default=[])
    parser.add_argument("--crt",type=Path)
    main(**vars(parser.parse_args()))
