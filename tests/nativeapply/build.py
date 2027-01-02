#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build and audit the two freestanding execution paths on the native OS."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from verify_native import ROOT, audit, require, save, digest
from live_apply import prepare

ROWS=(0,511,512,1516,3290,6929,7480,9662)
ERRORS=(81,81,83,83,83,84,84,84,86,87,88,88,88,88,85)
EXPECTED={
    "Stress": b"PASS depth 100000, over 100000, arity 65535, slots 8192, allocations 112298, live 0, pages 0\n",
    "Shared": b"PASS 4 workers, 16384 shared calls, 16386 allocations, live 0, pages 0\n",
}


def build(inputs, objects, out, prefix="", view=None):
    elf=os.name!="nt"
    suffix="" if elf else ".exe"
    out=out.resolve()
    inputs=inputs.resolve()
    objects=objects.resolve()
    test=ROOT/"tests/nativeapply"
    prepare(inputs,objects,out,elf)
    defines=[] if elf else ["--defsym","WIN64=1"]
    ld=(["-m","elf_x86_64","-static","--build-id=none","-z","noexecstack","-e","_start"] if elf else
        ["-m","i386pep","--subsystem","console:6.1","--major-os-version","6","--minor-os-version","1",
         "--stack","33554432,4194304","--no-insert-timestamp","--dynamicbase","--nxcompat",
         "--disable-high-entropy-va","-s","-e","win_start"])
    libs=[] if elf else ["-lkernel32"]
    def run(*args,rc=0,silent=True):
        p=subprocess.run(args,cwd=out,stdin=subprocess.DEVNULL,capture_output=True,timeout=1200)
        require(p.returncode==rc and not p.stderr and (not silent or not p.stdout),
                (args,p.returncode,p.stdout[:190],p.stderr[:365]))
        return p.stdout
    def assemble(stem,file,*options):
        run(prefix+"as","--64","--fatal-warnings",*defines,"-I",(ROOT/"lean4").as_posix(),
            "-I",test.as_posix(),*options,"-o",stem+".o",file.as_posix())
    def link(stem,*objs):
        name=stem+suffix
        run(prefix+"ld",*ld,"-Map="+stem+".map","-o",name,*objs,"Runtime.o",*libs)
        return out/name
    hashes={}
    for stem in ["Runtime","Run","Stress","Shared"]:
        assemble(stem,ROOT/"lean4/boxed-apply.s" if stem=="Runtime" else test/(stem+".s"))
        name=stem+".o"
        hashes[name]=digest((out/name).read_bytes())
        if view:
            run(view.resolve(),"dump",name,stem+".field64",silent=False)
            run(view.resolve(),"build",stem+".field64",stem+".back",silent=False)
            require((out/name).read_bytes()==(out/(stem+".back")).read_bytes(),("fields",stem))
    for name in ["Table","Recovered"]:
        assemble(name,Path(name+".s"))
    for stem,material in [("Object","Functions.a"),("Listing","Recovered.o")]:
        exe=link(stem,"Run.o","Table.o",material)
        audit(exe,out/(stem+".map"),inputs,objects,out/("Audit"+stem),elf)
        hashes[exe.name]=digest(exe.read_bytes())
        expected=(out/"Expected.txt").read_bytes()
        result=run(exe,silent=False)
        require(result==expected,stem)
        save(out/(stem+".txt"),result)
        for row in ROWS:
            line=run(exe,str(row),silent=False)
            require(line.startswith(f"PASS row {row}, 2 trials, ".encode()),row)
            if stem=="Object":
                save(out/f"Row{row}.txt",line)
            else:
                require(line==(out/f"Row{row}.txt").read_bytes(),row)
        for args in [["-1"],["9663"],["10000"],["x"],["34a"],[""],["0","1"],["000000010000"]]:
            require(run(exe,*args,rc=64,silent=False)==b"Usage: lean-box [0..9662]\n",args)
    for stem,expect in EXPECTED.items():
        exe=link(stem,stem+".o")
        for i in range(3):
            require(run(exe,silent=False)==expect,(stem,i))
        save(out/(stem+".txt"),expect)
        hashes[exe.name]=digest(exe.read_bytes())
    for i,code in enumerate(ERRORS,1):
        name=f"Invalid{i:02d}"
        assemble(name,test/"Invalid.s","--defsym",f"CASE={i}")
        run(link(name,name+".o"),rc=code)
    report=dict(hashes=hashes,rows=ROWS,invalid_api=ERRORS,invalid_cli_per_path=8,
                native="ELF" if elf else "PE",fields=bool(view))
    save(out/"Build.json",(json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    print("PASS",report)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for item in ("inputs","objects","out"):
        p.add_argument(item,type=Path)
    p.add_argument("--prefix",default="")
    p.add_argument("--view",type=Path)
    build(**vars(p.parse_args()))
