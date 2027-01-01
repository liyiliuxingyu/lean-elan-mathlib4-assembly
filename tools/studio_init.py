#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the Windows 166 overlay without changing any input archive."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SEED = "50ee99ad84c0d03390ea82697196142918e757f0a02a9acbcef20372b68ba04b"
KIT = "b78ea69dbce2d0dac69233157f520e38e4b46314c660ceb08c7125ee0c884e0f"
ARCHIVE = "06e51d9fc82062d8725c8f164fba2a330b9125531a95893cd10cf4c346b5600a"
LIB = "Lean-Builder/lib/libLeanAsm.a"
BUILD = "Lean-Builder/BUILDER.json"
PREFIX = "LeanAsm/"
FIRST = "90d88801a783e0aa7db79a81b1f7201206a503ececed2d83351f625af90ec859"
CHANGED = {LIB, BUILD, "SDK.sha256", "ORIGIN.json", "README.txt", "SHA256SUMS.txt",
           "Lean-Builder/Field-Test.cmd", "Lean-Builder/README.txt"}


def require(condition, value):
    if not condition:
        raise ValueError(value)


def sign(x):
    if isinstance(x, bytes):
        return sha256(x).hexdigest()
    h=sha256()
    with x.open("rb") as f:
        for b in iter(lambda: f.read(4<<20), b""):
            h.update(b)
    return h.hexdigest()


def encode(data):
    return (json.dumps(data,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()


def lines(table):
    return "".join(table[k]+"  "+k+"\n" for k in sorted(table)).encode()


def text(s):
    return (s.strip()+"\n").replace("\r\n","\n").replace("\n","\r\n").encode()


def parse(data):
    items = [line.split("  ",1) for line in data.decode().splitlines()]
    values = {k:h for h,k in items}
    require(len(values)==len(items) and all(re.fullmatch("[0-9a-f]{64}",s) for s in values.values()),"manifest")
    return values


def overlay(base,kit,archive,checks):
    templates=ROOT/"windows/initializers"
    require(sign(base)==SEED and sign(kit)==KIT,"use the original stage 154 and 165 packages")
    library=archive/"libLeanAsm.a"
    require(sign(library)==ARCHIVE,"combined static library")
    with zipfile.ZipFile(base) as z:
        files={f.filename[len(PREFIX):]:f.file_size for f in z.infolist()}
        require(len(files)==len(z.namelist())==74101,"inventory")
        def load(k):
            return z.read(PREFIX+k)
        original=parse(load("SHA256SUMS.txt"))
        sdk=parse(load("SDK.sha256"))
        require(original.keys()==files.keys()-{"SHA256SUMS.txt"} and
                all(original[k]==v for k,v in sdk.items()),"seed manifest")
        old=json.loads(load(BUILD))
        parent=json.loads(load("ORIGIN.json"))
        readme=load("Lean-Builder/README.txt").decode("utf-8-sig")
        field=load("Lean-Builder/Field-Test.cmd")
    result={LIB:library}
    def put(k,b):
        require(k not in result and (k not in files or k in CHANGED),k)
        result[k]=b
    with zipfile.ZipFile(kit)as z:
        require(len(z.infolist())==126,"test kit")
        for f in z.infolist():
            put("Win7/"+f.filename,z.read(f))
    put("Checks/Archive.json",(archive/"Archive.json").read_bytes())
    for name in ["All","Basic","Rows","Linux","WindowsTest","LinuxTest"]:
        put("Checks/"+name+".json",(checks/name/"Results.json").read_bytes())
    for name in ["Observed.tsv","Guard-Counts.json"]:
        b=(checks/"WindowsHistory"/name).read_bytes()
        require(b==(checks/"LinuxHistory"/name).read_bytes(),name)
        put("Checks/"+name,b)
    require(sign(result["Checks/Observed.tsv"])=="0fa27f3734401d77822e306c41ad19cc4be2ca313f566c37d968c50e074bd71a","history")
    put("Lean-Builder/examples/BinomialRows.lean",(ROOT/"examples/BinomialRows.lean").read_bytes())
    put("Lean-Builder/examples/Rows.expected",(templates/"Rows.expected").read_bytes())
    for name in ["Test-Rows.cmd","Open-Rows.cmd","Win7-Test.cmd","README.txt"]:
        value=(templates/name).read_text("utf8")
        if name=="Test-Rows.cmd":
            values={"SOURCE":sign(result["Lean-Builder/examples/BinomialRows.lean"]),
                    "OUTPUT":sign(result["Lean-Builder/examples/Rows.expected"]),
                    "OBJ":"c771124b268ff471d37126dee66fa8835df2a7620a32f7a975e327fa574598c8",
                    "EXE":json.loads(result["Checks/Rows.json"])["sha256"],"LIBRARY":ARCHIVE}
            for k,v in values.items():
                require(value.count("@"+k+"@")==1,k)
                value=value.replace("@"+k+"@",v)
        require(name.endswith(".txt") or value.isascii(),name)
        put(name,text(value))
    exe=json.loads(result["Checks/Basic.json"])["sha256"]
    require(field.count(FIRST.encode())==1 and re.fullmatch("[a-f0-9]{64}",exe),"basic example")
    put("Lean-Builder/Field-Test.cmd",field.replace(FIRST.encode(),exe.encode()))
    title="LeanAsm 166 · Windows x64\n请先看上一级目录的 README.txt。新版静态库替换了 33,854 个初始化入口。\n"
    readme=readme.replace("本工具与 Win7-Test.cmd 所在的手写汇编便携包分别提供。","Win7-Test.cmd 在上一级目录。")
    put("Lean-Builder/README.txt",text(title+"\n"+readme))
    for k in list(old["files"])+["examples/BinomialRows.lean","examples/Rows.expected"]:
        key="Lean-Builder/"+k
        if key in result:
            old["files"][k]=ARCHIVE if key==LIB else sign(result[key])
    old["initializers"]=dict(replaced=33854,archive=ARCHIVE)
    put(BUILD,encode(old))
    parent["previous_studio_sha256"]=SEED
    parent["init_kit_sha256"]=KIT
    parent["init_archive"]=json.loads(result["Checks/Archive.json"])
    parent["material"][LIB]="libLeanAsm.a from tools/init_archive.py"
    parent["stage"]=166
    sdk_keys=set(sdk)|{"Lean-Builder/examples/BinomialRows.lean","Lean-Builder/examples/Rows.expected"}
    parent["files"]=len(sdk_keys)-1
    parent["bytes"]=sum((result[k].stat().st_size if k==LIB else len(result[k])) if k in result
                         else files[k] for k in sdk_keys-{"ORIGIN.json"})
    put("ORIGIN.json",encode(parent))
    pins=dict(original)
    pins.update({k:ARCHIVE if k==LIB else sign(b)for k,b in result.items()})
    put("SDK.sha256",lines({k:pins[k] for k in sdk_keys}))
    pins["SDK.sha256"]=sign(result["SDK.sha256"])
    put("SHA256SUMS.txt",lines(pins))
    require(CHANGED<=result.keys() and len({k.lower()for k in pins})==len(pins),"result set")
    return result


def write_studio(base,updates,dest):
    pins=parse(updates["SHA256SUMS.txt"])
    names=sorted([*pins,"SHA256SUMS.txt"])
    with zipfile.ZipFile(base)as src, zipfile.ZipFile(dest,"x",allowZip64=True)as z:
        for i,k in enumerate(names):
            require(k and k==Path(k).as_posix() and not k.startswith("/") and
                    ".."not in k.split("/") and "\\" not in k and ":" not in k,k)
            info=zipfile.ZipInfo(PREFIX+k,(2027,1,1,0,0,0))
            info.create_system=3
            info.external_attr=(0o100755 if k.endswith((".cmd",".exe",".sh"))or
                    ("/Linux/"in k and not k.endswith(".field64")) else 0o100644)<<16
            info.compress_type=zipfile.ZIP_DEFLATED
            h=sha256()
            with z.open(info,"w")as out:
                if k in updates and k!=LIB:
                    h.update(updates[k])
                    out.write(updates[k])
                else:
                    with (updates[k].open("rb") if k==LIB else src.open(PREFIX+k))as f:
                        for block in iter(lambda:f.read(2<<20),b""):
                            h.update(block)
                            out.write(block)
            if k!="SHA256SUMS.txt":
                require(h.hexdigest()==pins[k],k)
            if i%5000==0:
                print("Written",i+1,len(names),flush=True)
    print("PASS",len(names),dest.stat().st_size,sign(dest))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ["base","kit","archive","checks","dest"]:
        cli.add_argument(k,type=Path)
    a=cli.parse_args()
    write_studio(a.base,overlay(a.base,a.kit,a.archive,a.checks),a.dest)
