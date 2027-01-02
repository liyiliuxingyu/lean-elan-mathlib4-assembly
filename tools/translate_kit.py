#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Package the signed-integer Mathlib translation experiment and its evidence."""
import argparse
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
TEST=ROOT/"tests/translate"
sys.path.insert(0,str(TEST))
from build_shift import cases, digest, require, SAMPLE, FILES, PROGRAMS
from chart import verify


def assets(win,linux,previous,win_view,elf_view,verified,full,page):
    files={}
    def add(k,v):
        require(k not in files and re.fullmatch("[a-zA-Z0-9/_+.-]+",k) and ".." not in k,k)
        files[k]=v.read_bytes() if isinstance(v,Path) else v
    kit=TEST/"kit"
    add("LICENSE",ROOT/"LICENSE")
    for f in sorted((previous/"LICENSES").rglob("*")):
        if f.is_file():
            add(f.relative_to(previous).as_posix(),f)
    require(any(k.startswith("LICENSES/") for k in files),"missing third-party licenses")
    add("Index.html",page)
    for k in ["Example/Input.c","Example/coff.s","Example/elf.s","Windows/VerifyAssembly.exe"]:
        add(k,previous/k)
    require(digest(files["Example/Input.c"])==SAMPLE,"wrong Mathlib wrapper")
    for k in ("abi","call","memory","refs"):
        name="lean4/boxed-"+k+".inc"
        add("Source/"+name,ROOT/name)
    for k in ["lean4/boxed-apply.s","tests/nativeapply/Console.inc","tests/translate/Numbers.inc",
              "tests/translate/Shift.s","tests/translate/build_shift.py","examples/TranslatedSquare.lean",
              "windows/audit.py","windows/win7-apis.tsv"]:
        add("Source/"+k,ROOT/k)
    add("Evidence/Fields.json",verified/"Fields.json")
    stats=json.loads(files["Evidence/Fields.json"])
    table=[]
    for j,(args,truth,rc) in enumerate(cases()):
        table.append([j,rc,len(truth.splitlines()),digest(truth)])
        if truth:
            add("Example/"+["Default","Signed","Grid","Prefix"][j]+".txt",truth)
    require(len(table)==14 and sum(r[2] for r in table)==528,"test cases")
    add("Evidence/Trials.json",(json.dumps(table,indent=2)+"\n").encode())
    for fmt,name,where,viewer,suffix in [
        ("coff","Windows",win,win_view,".exe"),("elf","Linux",linux,elf_view,"")]:
        data=json.loads((where/"Build.json").read_bytes())
        require(data["platform"]==fmt and data["trials"]==table and
                json.loads((full/fmt/"Trials.json").read_bytes())==table,name)
        add(name+"/Build.json",where/"Build.json")
        add(name+"/lean-c-apply"+suffix,previous/name/("lean-c-apply"+suffix))
        add(name+"/lean-fieldview"+suffix,viewer)
        need={k+ext for k in FILES for ext in (".o",".field64")}|{k+suffix for k in PROGRAMS}|{"Translation.s"}
        require(need==data["hashes"].keys(),name)
        for k,h in data["hashes"].items():
            add(name+"/"+k,where/k)
            require(digest(files[name+"/"+k])==h,k)
        require(files[name+"/Translation.field64"]==(verified/(fmt+".field64")).read_bytes(),fmt)
        require(files[name+"/Translation.s"]==files["Example/"+fmt+".s"],fmt)
        require(stats[fmt]["counts"]["objects"]==9663 and stats[fmt]["counts"]["fixups"]==17197,fmt)
        base="Evidence/"+name+"/"
        add(base+"Translation.txt",verified/(fmt+".txt"))
        add(base+"Archive.json",full/fmt/"Archive.json")
        for kind in [*PROGRAMS,"Shift"]:
            live=kind=="Shift"
            path=full/fmt/"Shift.json" if live else where/("Audit"+kind)/"Results.json"
            add(base+kind+".json",path)
            record=json.loads(files[base+kind+".json"])
            verify(record,fmt,kind)
            if not live:
                require(record["image"]==data["hashes"][kind+suffix],kind)
            for j,(args,truth,rc) in enumerate(cases()):
                folder=full/fmt if live else where
                require((folder/f"{kind}{j}.out").read_bytes()==truth,(name,kind,j))
        for fn in ["Program.c","Program.o","Program.s"]:
            add("Full/"+name+"/"+fn,full/fmt/fn)
        require(digest(files["Full/"+name+"/Program.o"])==record["caller"]["object"],name)
    require(files["Full/Windows/Program.c"]==files["Full/Linux/Program.c"] and
            b"lp_mathlib_translate___redArg(" in files["Full/Linux/Program.c"],"native binding")
    for k in ["Rebuild.py","Linux.sh"]:
        add(k,kit/k)
    add("README.txt",b"\xef\xbb\xbf"+(kit/"README.txt").read_bytes())
    checks=[]
    for k in sorted(files):
        if k.startswith(("Windows/","Example/")) or k=="Linux/Translation.o":
            if not k.endswith("VerifyAssembly.exe"):
                checks.append('call :check "'+k.replace("/","\\")+'" '+digest(files[k])+" || goto done")
    template=(kit/"Win7-Test.cmd").read_text("ascii")
    require(template.count("@CHECK@")==1,"batch file")
    add("Win7-Test.cmd",template.replace("@CHECK@","\n".join(checks)).replace("\n","\r\n").encode())
    return files


def package(win,linux,previous,win_view,elf_view,verified,full,page,destination):
    files=assets(win,linux,previous,win_view,elf_view,verified,full,page)
    pins=json.loads((TEST/"kit/pins.json").read_bytes())
    require({k:digest(v) for k,v in files.items()}==pins,"unexpected kit member")
    files["SHA256SUMS.txt"]="".join(pins[k]+"  "+k+"\n" for k in sorted(files)).encode()
    require(len(set(k.lower() for k in files))==len(files),"path collision")
    with zipfile.ZipFile(destination,"x") as z:
        for k in sorted(files):
            executable=k=="Linux.sh" or (k.startswith("Linux/") and not Path(k).suffix)
            f=zipfile.ZipInfo("LeanAsm-Translate/"+k,(2027,1,2,0,0,0))
            f.create_system=3
            f.external_attr=(0o100755 if executable else 0o100644)<<16
            z.writestr(f,files[k],zipfile.ZIP_DEFLATED,compresslevel=6)
    print("PASS",len(files),destination.stat().st_size,digest(destination.read_bytes()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in "win linux previous win_view elf_view verified full page destination".split():
        p.add_argument(k,type=Path)
    package(**vars(p.parse_args()))
