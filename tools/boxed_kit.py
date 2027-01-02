#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Assemble the native closure kit from pinned, independently built artifacts."""
import argparse
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
NATIVE=ROOT/"tests/nativeapply"
sys.path.insert(0,str(NATIVE))
from build import ROWS, ERRORS
from verify_native import digest, require


def assets(win,linux,previous,page,trace):
    files={}
    def add(k,v):
        data=v.read_bytes() if isinstance(v,Path) else v
        require(k not in files and re.fullmatch("[a-zA-Z0-9/_+.-]+",k) and ".." not in k,k)
        files[k]=data

    kit=NATIVE/"kit"
    add("LICENSE",ROOT/"LICENSE")
    for f in sorted((previous/"LICENSES").rglob("*")):
        if f.is_file():
            add(f.relative_to(previous).as_posix(),f)
    require(any(k.startswith("LICENSES/") for k in files),"licenses")
    add("Index.html",page)
    for k in ["Results.json","Example/coff.s","Example/elf.s","Windows/VerifyAssembly.exe"]:
        add(k,previous/k)
    add("C/Apply.tsv",previous/"Library.tsv")
    for i in range(19):
        k=f"C/C{i:03d}.batch"
        add(k,previous/k)
    for k in ("abi","call","memory","refs"):
        name="lean4/boxed-"+k+".inc"
        add("Source/"+name,ROOT/name)
    for k in ("lean4/boxed-apply.s","windows/audit.py","windows/win7-apis.tsv"):
        add("Source/"+k,ROOT/k)
    sources={
        "nativeapply":"Console.inc Row.inc Run.s Stress.s Shared.s Oracle.c Invalid.s build.py verify_native.py",
        "apply":"cases_apply.py live_apply.py trace_apply.py verify_apply.py groups_apply.py verify_live.py",
        "call":"cases_call.py","leaf":"cases.py native.py verify.py","init":"verify_image.py",
    }
    for d,names in sources.items():
        for name in names.split():
            k="tests/"+d+"/"+name
            add("Source/"+k,ROOT/k)
    for d,p,suffix in (("Windows",win,".exe"),("Linux",linux,"")):
        values=json.loads((p/"Build.json").read_bytes())
        require(values["fields"] and tuple(values["invalid_api"])==ERRORS and tuple(values["rows"])==ROWS,d)
        add(d+"/Build.json",p/"Build.json")
        for stem in ("lean-c-apply","lean-fieldview"):
            add(d+"/"+stem+suffix,previous/d/(stem+suffix))
        for stem in ("Runtime","Run","Stress","Shared"):
            add(d+"/"+stem+".field64",p/(stem+".field64"))
        for k,h in values["hashes"].items():
            add(d+"/"+k,p/k)
            require(digest(files[d+"/"+k])==h,k)
        for stem in ("Object","Listing"):
            folder=p/("Audit"+stem)
            for k in ("Native.json","Results.json","Verified.tsv"):
                add("Evidence/"+d+"/"+stem+"/"+k,folder/k)
            require(json.loads((folder/"Results.json").read_bytes())["executable"]==
                    values["hashes"][stem+suffix],stem)
            require((p/(stem+".txt")).read_bytes()==(p/"Expected.txt").read_bytes(),stem)
    for k in ["Expected.txt","Stress.txt","Shared.txt",*[f"Row{i}.txt" for i in ROWS]]:
        data=(win/k).read_bytes()
        require(data==(linux/k).read_bytes(),k)
        add(k if k=="Expected.txt" else "Example/"+k,data)
    require(digest(trace.read_bytes())=="b360a90b5587d7b683918b7f0782de494612ba0483e974b879bfa42f1aa8cce5","oracle")
    add("Evidence/Oracle.txt",trace)
    add("Rebuild.py",kit/"Rebuild.py")
    add("Linux.sh",kit/"Linux.sh")
    add("README.txt",b"\xef\xbb\xbf"+(kit/"README.txt").read_bytes())
    checks=[]
    for k in sorted(files):
        if k.startswith(("Windows/","Example/")) or k in ("C/C006.batch","Expected.txt"):
            if not k.endswith("VerifyAssembly.exe"):
                checks.append('call :check "'+k.replace("/","\\")+'" '+digest(files[k])+" || goto done")
    template=(kit/"Win7-Test.cmd").read_text("ascii")
    require(template.count("@CHECK@")==1,"script")
    add("Win7-Test.cmd",template.replace("@CHECK@","\n".join(checks)).replace("\n","\r\n").encode())
    return files


def package(win,linux,previous,page,trace,destination):
    files=assets(win,linux,previous,page,trace)
    pins=json.loads((NATIVE/"kit/pins.json").read_bytes())
    require({k:digest(v) for k,v in files.items()}==pins,"unexpected kit member")
    files["SHA256SUMS.txt"]="".join(pins[k]+"  "+k+"\n" for k in sorted(files)).encode()
    require(len(set(k.lower() for k in files))==len(files),"path collision")
    with zipfile.ZipFile(destination,"x") as z:
        for k in sorted(files):
            is_exe=k=="Linux.sh" or (k.startswith("Linux/") and not Path(k).suffix)
            f=zipfile.ZipInfo("LeanAsm-Boxed/"+k,(2027,1,2,0,0,0))
            f.create_system=3
            f.external_attr=(0o100755 if is_exe else 0o100644)<<16
            z.writestr(f,files[k],zipfile.ZIP_DEFLATED,compresslevel=6)
    print("PASS",len(files),destination.stat().st_size,digest(destination.read_bytes()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in "win linux previous page trace destination".split():
        p.add_argument(k,type=Path)
    package(**vars(p.parse_args()))
