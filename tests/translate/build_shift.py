#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the isolated integer translation example, reassemble it and run both versions."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import subprocess

ROOT=Path(__file__).resolve().parents[2]
SAMPLE="d79896e04d1dac08fb9d3a81b85d4623f35df0ae2f067795a9c31c8bd92b76b2"
FILES=["Driver","Runtime","Translation","Back"]
PROGRAMS=["Object","Listing"]
BOUND=23170


def require(ok,where):
    if not ok:
        raise ValueError(where)


def digest(data):
    return sha256(data).hexdigest()


def save(p,b):
    with p.open("xb") as out:
        out.write(b)


def expected(pairs):
    return "".join(f"a = {a}, x = {x}, (x-a)^2 = {(x-a)**2}\n" for a,x in pairs).encode()


def cases():
    yield [],expected([(3,13),(5,2),(-4,7),(0,0),(23170,-23170)]),0
    yield ["00001","-00","-7","-10"],expected([(1,0),(-7,-10)]),0
    edges=[-23170,-23169,-100,-11,-1,0,1,2,5,30,128,1441,23169,23170]
    pairs=[(a,x) for a in edges for x in edges]
    r=random.Random(169)
    pairs.extend((r.randint(-BOUND,BOUND),r.randint(-BOUND,BOUND)) for _ in range(324))
    yield [str(v) for pair in pairs for v in pair],expected(pairs),0
    yield ["-42","19","10"],expected([(-42,19)]),2
    for args in [["+3","8"],["1"],["1","23171"],["-23171","0"],["-","0"],["","5"],
                 ["0","1.0"],["2 3","4"],["1","-1x"],["012345678901234567890123456789012345678901234567890","1"]]:
        yield args,b"",2


def run_trials(exe,out):
    records=[]
    for j,(args,truth,rc) in enumerate(cases()):
        p=subprocess.run([exe,*args],cwd=out,stdin=subprocess.DEVNULL,timeout=240,capture_output=True)
        require(p.returncode==rc and p.stdout==truth and not p.stderr,(exe,j,p.returncode,p.stdout[:160]))
        records.append([j,rc,len(truth.splitlines()),digest(truth)])
        save(out/f"{exe.stem}{j}.out",p.stdout)
    return records


def build(tools,source,out,prefix=""):
    out=out.resolve()
    out.mkdir(parents=True)
    source=source.resolve(strict=True)
    tools=tools.resolve(strict=True)
    require(digest(source.read_bytes())==SAMPLE,"example C source")
    windows=os.name=="nt"
    host="coff" if windows else "elf"
    suffix=".exe" if windows else ""
    compiler=tools/("lean-c-apply"+suffix)
    viewer=tools/("lean-fieldview"+suffix)
    assembler=prefix+"as"
    linker=prefix+"ld"
    defines=["--defsym","WIN64=1"] if windows else []
    flags=(["-m","i386pep","--subsystem","console:6.1","--major-os-version","6","--minor-os-version","1",
            "--stack","33554432,4194304","--no-insert-timestamp","--dynamicbase","--nxcompat",
            "--disable-high-entropy-va","-s","-e","win_start"] if windows else
           ["-m","elf_x86_64","-static","--build-id=none","-z","noexecstack","-e","_start"])
    libs=["-lkernel32"] if windows else []
    def run(*args):
        p=subprocess.run(args,cwd=out,stdin=subprocess.DEVNULL,timeout=240,capture_output=True)
        require(p.returncode==0 and not p.stderr,(args,p.returncode,p.stderr[:320]))
    def assemble(key,path):
        run(assembler,"--64","--fatal-warnings",*defines,"-I",(ROOT/"lean4").as_posix(),
            "-I",(ROOT/"tests/nativeapply").as_posix(),"-I",(ROOT/"tests/translate").as_posix(),
            "-o",key+".o",path.as_posix())
    def same(a,b):
        require((out/a).read_bytes()==(out/b).read_bytes(),(a,b))
    for target in ("coff","elf"):
        run(compiler,"--"+target,source,target+".o")
        run(compiler,"--recover",target+".o",target+".s")
        run(compiler,"--assemble",target+".s",target+".back")
        same(target+".o",target+".back")
    for ext in (".o",".s"):
        save(out/("Translation"+ext),(out/(host+ext)).read_bytes())
    assemble("Driver",ROOT/"tests/translate/Shift.s")
    assemble("Runtime",ROOT/"lean4/boxed-apply.s")
    assemble("Back",out/"Translation.s")
    inventory=["Translation.s"]
    for stem in FILES:
        run(viewer,"dump",stem+".o",stem+".field64")
        run(viewer,"build",stem+".field64",stem+".recovered")
        same(stem+".o",stem+".recovered")
        inventory.extend([stem+".o",stem+".field64"])
    tested={}
    for stem,material in zip(PROGRAMS,["Translation.o","Back.o"],strict=True):
        name=stem+suffix
        run(linker,*flags,"-Map="+stem+".map","-o",name,"Driver.o",material,"Runtime.o",*libs)
        inventory.append(name)
        tested[stem]=run_trials(out/name,out)
    require(tested["Object"]==tested["Listing"],"trial history")
    hashes={k:digest((out/k).read_bytes()) for k in inventory}
    data=dict(platform=host,hashes=hashes,trials=tested["Object"],rows=sum(r[2] for r in tested["Object"]))
    save(out/"Build.json",(json.dumps(data,sort_keys=True,indent=2)+"\n").encode())
    print("PASS",host,len(inventory),"artifacts,",2*len(data["trials"]),"runs,",data["rows"],"lines per program")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("tools","source","out"):
        p.add_argument(k,type=Path)
    p.add_argument("--prefix",default="")
    build(**vars(p.parse_args()))
