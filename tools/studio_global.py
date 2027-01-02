#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Integrate the global archive, test driver and portable compiler into a new Windows ZIP."""
import argparse
from studio_apply import safe, copy_records
import json
from pathlib import Path
import re
import zipfile
from studio_init import ROOT, PREFIX, LIB, BUILD, require, sign, parse, lines, text, encode, write_studio

SEED = "ffac804c37acd59fe8b14b195210a43d3e13390684c7b616fcde49cef143b8ac"
KIT = "22fcf74e8c09ace05246b48a0bead6e62ad08e107b8d131798e04749aa98d3a3"
ARCHIVE = "225175a18c9724f9178c3aaf634392fbd7841fdabab732af9413ed97ae9c27c7"
PARENT = "2a67c9058e5508722a0fbe37e386077db41e467e32eec1ed3fcbb5a115da1bee"
TEMPLATES = ROOT/"windows/global"
CHANGE = {LIB,BUILD,"ORIGIN.json","README.txt","SHA256SUMS.txt","SDK.sha256",
          "Lean-Builder/Field-Test.cmd","Lean-Builder/README.txt","Test-Rows.cmd",
          "Test-Translate.cmd","Lean-Builder/lean-fieldview.exe"}


def overlay(base,kit,library,checks):
    require(sign(base)==SEED and sign(kit)==KIT and sign(library)==ARCHIVE,"expected original ZIPs and archive")
    result={LIB:library}
    with zipfile.ZipFile(base) as z:
        files={info.filename[len(PREFIX):]:info.file_size for info in z.infolist()}
        require(len(files)==len(z.infolist())==74349,"base inventory")
        def load(k):
            return z.read(PREFIX+k)
        pins=parse(load("SHA256SUMS.txt"))
        sdk=parse(load("SDK.sha256"))
        require(pins.keys()==files.keys()-{"SHA256SUMS.txt"} and pins[LIB]==PARENT and
                all(pins[k]==v for k,v in sdk.items()),"seed manifest")
        old=json.loads(load(BUILD))
        parent=json.loads(load("ORIGIN.json"))
        readme=load("Lean-Builder/README.txt").decode("utf-8-sig").replace("\r\n","\n")
        readme=readme.split("\n\n",1)[1]
        field=load("Lean-Builder/Field-Test.cmd")
        rows=load("Test-Rows.cmd")
        example=load("Lean-Builder/examples/TranslatedSquare.lean")
        answer=load("Lean-Builder/examples/Translated.expected")
        require(pins["Lean-Builder/lean-fieldview.exe"]==
                "68071624860eb38362e727f3afcd3db54f89fe0bde1d7bfab9d6b63f3cfd22df","previous viewer")
        aim=json.loads(load("Checks/Basic.json"))["sha256"]
        oldrows=json.loads(load("Checks/Rows.json"))["sha256"]
    changed=CHANGE|{k for k in files if k.startswith("Checks/")}
    def put(k,b):
        safe(k)
        require(k not in result and (k not in files or k in changed),k)
        result[k]=b
    with zipfile.ZipFile(kit) as z:
        require(len(z.infolist())==171,"portable inventory")
        for f in z.infolist():
            put("Global/"+f.filename,z.read(f))
    report=json.loads((TEMPLATES/"checks.json").read_bytes())
    for k,h in report.items():
        require(re.fullmatch("[a-zA-Z0-9_.-]+",k) and ".." not in k,k)
        b=(checks/k).read_bytes()
        require(sign(b)==h,k)
        put("Checks/"+k,b)
    def info(name):
        return json.loads(result["Checks/"+name+".json"])
    ar = info("Archive")
    require(ar["archive"]==ARCHIVE and ar["base"]==PARENT and ar["replaced"]==15011 and
            ar["retained"]==55632 and ar["aliases"]==19523, "archive")
    for name in ("All","Basic","Rows","Shift"):
        require(info(name)["sha256"]==info(name+".calls")["image"]==
                info(name+".globals")["executable"],name)
    require(sign(result["Checks/Dispatch.exe"])==info("Dispatch.calls")["image"]==
            info("Dispatch.globals")["executable"], "dispatch")
    require(info("Live.globals")["counts"]["functions"]==15011,"driver")
    prefix="Global/LeanAsm-Global/"
    put("Lean-Builder/lean-fieldview.exe", result[prefix+"Windows/lean-fieldview.exe"])
    values={"SOURCE":sign(example),"OUTPUT":sign(answer),"DISPATCH":sign(result["Checks/Dispatch.exe"]),
            "DISPATCH_TEXT":sign(result["Checks/Dispatch.txt"]),"C":sign(result["Checks/Shift.c"]),
            "OBJ":info("Shift.calls")["caller"]["object"],"EXE":info("Shift")["sha256"],"LIBRARY":ARCHIVE}
    live={"LIBRARY":ARCHIVE,"VIEWER":sign(result["Lean-Builder/lean-fieldview.exe"]),
          "CC":sign(result[prefix+"Windows/lean-c-global.exe"]),"SAMPLE":sign(result[prefix+"C/C028.bin"]),
          "DRIVER":sign(result["Checks/Live.s"]),"TABLE":sign(result["Checks/Globals.inc"]),
          "TRACE":sign(result["Checks/Live.txt"]),"COFF":sign(result["Checks/coff.field64"]),
          "ELF":sign(result["Checks/elf.field64"]),"OBJECT":sign(result["Checks/Live.obj"]),
          "PROGRAM":info("Live.globals")["executable"]}
    for name in ["Open-Global.cmd","Test-Global.cmd","Test-Translate.cmd","README.txt"]:
        value=(TEMPLATES/name).read_text("utf8")
        if name.startswith("Test-"):
            for k,v in (live if name=="Test-Global.cmd" else values).items():
                require(value.count("@"+k+"@")==1 and re.fullmatch("[a-f0-9]{64}",v), k)
                value=value.replace("@"+k+"@",v)
            if name=="Test-Global.cmd":
                for key,kind in (("ASFLAGS","asm_flags"),("LINKFLAGS","link_flags")):
                    flags=" ".join(old["flags"][kind]).replace("@","%builder%")
                    value=value.replace("@"+key+"@",flags)
            require(not re.search(r"@[A-Z_]+@",value),name)
        require(name.endswith(".txt") or value.isascii(),name)
        put(name,text(value))
    def update(b,a,h):
        require(b.count(a.encode())==1,a)
        return b.replace(a.encode(),h.encode())
    put("Lean-Builder/Field-Test.cmd", update(field,aim,info("Basic")["sha256"]))
    rows=update(update(rows,PARENT,ARCHIVE),oldrows,info("Rows")["sha256"])
    put("Test-Rows.cmd",update(rows,"33854 initializers and 9663 closure wrappers",
                              "33854 initializers, 9663 closure wrappers and 15011 global accessors"))
    title="LeanAsm 172 · Windows x64\n请先看上一级 README.txt。运行 Test-Global.cmd 可编译并逐个调用全局访问函数。"
    put("Lean-Builder/README.txt",text(title+"\n\n"+readme))
    for k in old["files"]:
        path="Lean-Builder/"+k
        if path in result:
            old["files"][k]=ARCHIVE if path==LIB else sign(result[path])
    for k in ("initializers","apply"):
        old[k]["archive"]=ARCHIVE
    old["globals"]=dict(replaced=15011,archive=ARCHIVE,modules=2093,aliases=19523)
    put(BUILD,encode(old))
    parent.update(previous_studio_sha256=SEED,global_kit_sha256=KIT,global_archive=ar,stage=172)
    parent["material"][LIB]="libLeanAsm.a from tools/global_archive.py"
    parent["material"]["Lean-Builder/lean-fieldview.exe"]="front-table ELF viewer from the global kit"
    parent["files"]=len(sdk)-1
    def size(k):
        if k==LIB:
            return library.stat().st_size
        return len(result[k]) if k in result else files[k]
    parent["bytes"]=sum(size(k) for k in set(sdk)-{"ORIGIN.json"})
    put("ORIGIN.json",encode(parent))
    pins.update({k:ARCHIVE if k==LIB else sign(b) for k,b in result.items()})
    put("SDK.sha256",lines({k:pins[k] for k in sdk}))
    pins["SDK.sha256"]=sign(result["SDK.sha256"])
    put("SHA256SUMS.txt",lines(pins))
    require(changed<=result.keys() and len({k.casefold() for k in pins})==len(pins),"result inventory")
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("base","kit","library","checks","dest"):
        p.add_argument(k,type=Path)
    p.add_argument("--recompress",action="store_true",help="use only public zipfile APIs and recompress every file")
    args=p.parse_args()
    updates=overlay(args.base,args.kit,args.library,args.checks)
    (write_studio if args.recompress else copy_records)(args.base,updates,args.dest)
