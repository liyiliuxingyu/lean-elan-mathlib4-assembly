#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Integrate the closure archive, SDK checks and small translation kit into a new Windows ZIP."""
import argparse
import copy
import json
from pathlib import Path
import re
import zipfile
from studio_init import ROOT, PREFIX, LIB, BUILD, require, sign, parse, lines, text, encode, write_studio

SEED = "c4fbf8855b4e6507415b4e5d7937115f9a3e0a3eded9dcbb72ce16c9eb537a3f"
KIT = "f973a5c1f283d6553444b0308141a629418aa87c1db134779c054928f2af3dd1"
ARCHIVE = "2a67c9058e5508722a0fbe37e386077db41e467e32eec1ed3fcbb5a115da1bee"
PARENT = "06e51d9fc82062d8725c8f164fba2a330b9125531a95893cd10cf4c346b5600a"
TEMPLATES = ROOT/"windows/translate"
CHANGE = {LIB,BUILD,"ORIGIN.json","README.txt","SHA256SUMS.txt","SDK.sha256",
          "Lean-Builder/Field-Test.cmd","Lean-Builder/README.txt","Test-Rows.cmd"}


def safe(k):
    require(k and not k.startswith("/") and Path(k).as_posix()==k and
            not set(k)&set('\\:*?"<>|') and ".." not in k.split("/"),k)


def overlay(base,kit,library,checks):
    require(sign(base)==SEED and sign(kit)==KIT and sign(library)==ARCHIVE,"expected original ZIPs and archive")
    result={LIB:library}
    with zipfile.ZipFile(base) as z:
        files={info.filename[len(PREFIX):]:info.file_size for info in z.infolist()}
        require(len(files)==len(z.infolist())==74241,"base inventory")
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
        aim=json.loads(load("Checks/Basic.json"))["sha256"]
        oldrows=json.loads(load("Checks/Rows.json"))["sha256"]
    changed=CHANGE|{k for k in files if k.startswith("Checks/")}
    def put(k,b):
        safe(k)
        require(k not in result and (k not in files or k in changed),k)
        result[k]=b
    with zipfile.ZipFile(kit) as z:
        require(len(z.infolist())==83,"portable inventory")
        for f in z.infolist():
            put("Translate/"+f.filename,z.read(f))
    report=json.loads((TEMPLATES/"checks.json").read_bytes())
    for k,h in report.items():
        require(re.fullmatch("[a-zA-Z0-9_.-]+",k) and ".." not in k,k)
        b=(checks/k).read_bytes()
        require(sign(b)==h,k)
        put("Checks/"+k,b)
    def info(name):
        return json.loads(result["Checks/"+name+".json"])
    require(info("Archive")["archive"]==ARCHIVE and info("Archive")["members"]==55632,"archive")
    for name in ("All","Basic","Rows","Shift"):
        require(info(name)["sha256"]==info(name+".calls")["image"],name)
    require(info("Shift.calls")["image"]==
            json.loads(result["Translate/LeanAsm-Translate/Evidence/Windows/Shift.json"])["image"],"demo")
    require(sign(result["Checks/Dispatch.exe"])==info("Dispatch.calls")["image"],"dispatch executable")
    src="Lean-Builder/examples/TranslatedSquare.lean"
    answer="Lean-Builder/examples/Translated.expected"
    put(src,(ROOT/"examples/TranslatedSquare.lean").read_bytes())
    put(answer,result["Translate/LeanAsm-Translate/Example/Default.txt"])
    require(result[src]==result["Translate/LeanAsm-Translate/Source/examples/TranslatedSquare.lean"],"source")
    for name in ["Open-Translate.cmd","Test-Translate.cmd","Test-Portable.cmd","README.txt"]:
        value=(TEMPLATES/name).read_text("utf8")
        if name=="Test-Translate.cmd":
            values={"SOURCE":sign(result[src]),"OUTPUT":sign(result[answer]),
                    "DISPATCH":sign(result["Checks/Dispatch.exe"]),"DISPATCH_TEXT":sign(result["Checks/Dispatch.txt"]),
                    "C":sign(result["Translate/LeanAsm-Translate/Full/Windows/Program.c"]),
                    "OBJ":info("Shift.calls")["caller"]["object"],"EXE":info("Shift")["sha256"],"LIBRARY":ARCHIVE}
            for k,v in values.items():
                require(value.count("@"+k+"@")==1 and re.fullmatch("[a-f0-9]{64}",v),k)
                value=value.replace("@"+k+"@",v)
        require(name.endswith(".txt") or value.isascii(),name)
        put(name,text(value))
    def update(b,a,h):
        require(b.count(a.encode())==1,a)
        return b.replace(a.encode(),h.encode())
    put("Lean-Builder/Field-Test.cmd",update(field,aim,info("Basic")["sha256"]))
    rows=update(update(rows,PARENT,ARCHIVE),oldrows,info("Rows")["sha256"])
    put("Test-Rows.cmd",update(rows,"33854 replacement functions","33854 initializers and 9663 closure wrappers"))
    title="LeanAsm 169 · Windows x64\n先看上一级 README.txt。平移示例位于 examples\\TranslatedSquare.lean。"
    put("Lean-Builder/README.txt",text(title+"\n\n"+readme))
    for k in set(old["files"])|{src.split("/",1)[1],answer.split("/",1)[1]}:
        path="Lean-Builder/"+k
        if path in result:
            old["files"][k]=ARCHIVE if path==LIB else sign(result[path])
    old["initializers"]["archive"]=ARCHIVE
    old["apply"]=dict(replaced=9663,archive=ARCHIVE,modules=2590)
    put(BUILD,encode(old))
    parent.update(previous_studio_sha256=SEED,translate_kit_sha256=KIT,
                  apply_archive=info("Archive"),stage=169)
    parent["material"][LIB]="libLeanAsm.a from tools/apply_archive.py"
    sdk_keys=set(sdk)|{src,answer}
    parent["files"]=len(sdk_keys)-1
    def size(k):
        if k==LIB:
            return library.stat().st_size
        return len(result[k]) if k in result else files[k]
    parent["bytes"]=sum(size(k) for k in sdk_keys-{"ORIGIN.json"})
    put("ORIGIN.json",encode(parent))
    pins.update({k:ARCHIVE if k==LIB else sign(b) for k,b in result.items()})
    put("SDK.sha256",lines({k:pins[k] for k in sdk_keys}))
    pins["SDK.sha256"]=sign(result["SDK.sha256"])
    put("SHA256SUMS.txt",lines(pins))
    require(changed<=result.keys() and len({k.casefold() for k in pins})==len(pins),"result inventory")
    return result


def copy_records(base,updates,dest):
    """Keep the original DEFLATE streams. Rebuild central offsets including ZIP64."""
    pins=parse(updates["SHA256SUMS.txt"])
    names=sorted([*pins,"SHA256SUMS.txt"])
    with zipfile.ZipFile(base) as src,base.open("rb") as data,zipfile.ZipFile(dest,"x",allowZip64=True) as dst:
        for i,k in enumerate(names):
            safe(k)
            if k in updates:
                info=zipfile.ZipInfo(PREFIX+k,(2027,1,2,0,0,0))
                info.create_system=3
                executable=k.endswith((".cmd",".exe",".sh")) or ("/Linux/" in k and not Path(k).suffix)
                info.external_attr=(0o100755 if executable else 0o100644)<<16
                info.compress_type=zipfile.ZIP_DEFLATED
                with dst.open(info,"w") as writer:
                    if k!=LIB:
                        writer.write(updates[k])
                    else:
                        with updates[k].open("rb") as f:
                            for block in iter(lambda:f.read(2<<20),b""):
                                writer.write(block)
            else:
                info=copy.copy(src.getinfo(PREFIX+k))
                require(not info.flag_bits and info.compress_type==zipfile.ZIP_DEFLATED and
                        info.file_size<2**31 and info.compress_size<2**31,k)
                data.seek(info.header_offset)
                # Old 64-bit offsets are only present in the central directory.
                info.extra=b""
                header=info.FileHeader(False)
                actual=data.read(len(header))
                require(actual[:4]==b"PK\x03\x04" and actual[6:]==header[6:] and
                        int.from_bytes(actual[4:6],"little") in (20,45),k)
                info.header_offset=dst.fp.tell()
                dst.fp.write(header)
                remaining=info.compress_size
                while remaining:
                    b=data.read(min(remaining,1<<20))
                    require(b,k)
                    dst.fp.write(b)
                    remaining-=len(b)
                dst.filelist.append(info)
                dst.NameToInfo[info.filename]=info
                dst.start_dir=dst.fp.tell()
            if i%10000==0:
                print("Packed",i+1,len(names),flush=True)
    print("PASS",len(names),dest.stat().st_size,sign(dest))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("base","kit","library","checks","dest"):
        p.add_argument(k,type=Path)
    p.add_argument("--recompress",action="store_true",help="use only public zipfile APIs and recompress every file")
    args=p.parse_args()
    updates=overlay(args.base,args.kit,args.library,args.checks)
    (write_studio if args.recompress else copy_records)(args.base,updates,args.dest)
