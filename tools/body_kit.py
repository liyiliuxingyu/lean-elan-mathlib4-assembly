#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Pack two Lean C body compilers, their field descriptions and the offline function corpus."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tests/body"))
from cases_body import CAPTURE,SELECTION,unpack,digest,require
from catalog_body import RESULTS,FIELDS



def assets(win, linux, tools, native, inputs, results, inventory, page):
    files = {}
    def add(key, b):
        require(key not in files and re.fullmatch("[a-zA-Z0-9/_+.-]+", key) and ".." not in key, key)
        files[key] = b.read_bytes() if isinstance(b, Path) else b
        require(files[key],key)

    template = ROOT/"tests/body/kit"
    add("LICENSE", ROOT / "LICENSE")
    for k in ("lean-c-body.s","body-parse.inc","body-ops.inc","body-object.inc",
              "body-read.inc","body-emit.inc","c-driver.inc","c-syntax.inc"):
        add("Source/lean4/"+k,ROOT/"lean4"/k)
    for k in ("BodyTest.s","verify_body.py","cases_body.py","run_body.py","round_body.py",
              "reference_body.py","model_body.py","groups_body.py","inspect_body.py",
              "fields_body.py","catalog_body.py","selection.tsv","limits_body.py","kit/Index.html.in"):
        add("Source/tests/body/"+k,ROOT/"tests/body"/k)
    for k in ("call/cases_call.py","leaf/cases.py","leaf/native.py","leaf/verify.py","fieldview/project.py"):
        add("Source/tests/"+k,ROOT/"tests"/k)
    for k in ("audit.py","win7-apis.tsv","build_body.py"):
        add("Source/windows/"+k,ROOT/"windows"/k)
    require(digest(files["Source/tests/body/selection.tsv"])==SELECTION,"selection")
    add("Index.html",page)
    for k in ("Windows","Linux"):
        for x in ("Verified.tsv","Runtime.json","Verify.json","Limits.txt","Results.json","Fields.json"):
            add("Evidence/"+k+"/"+x,native/k/x)
        require(digest(files["Evidence/"+k+"/Results.json"])==RESULTS and
                digest(files["Evidence/"+k+"/Fields.json"])==FIELDS,k)
        report=json.loads(files["Evidence/"+k+"/Verify.json"])
        require(digest(files["Evidence/"+k+"/Verified.tsv"])==report["table"],k)
    for group in ("LeanSDK", "Mathlib", "Packages"):
        folder = inventory / (group+"-index") / "LICENSES"
        require(folder.is_dir(), folder)
        for p in sorted(folder.rglob("*")):
            if p.is_file():
                k = "LICENSES/"+p.relative_to(folder).as_posix()
                if k in files:
                    require(p.read_bytes() == files[k], k)
                else:
                    add(k, p)
    for k in ["Windows/VerifyAssembly.exe", "Windows/lean-link.exe", "Windows/lean-link-elf.exe",
              "Windows/lean-fieldview.exe", "Linux/lean-link-elf", "Linux/lean-gui-link", "Linux/lean-fieldview"]:
        add(k, tools/k)
    add("Windows/lean-c-body.exe",win/"lean-c-body.exe")
    add("Windows/Body.field64",win/"Body.field64")
    add("Linux/lean-c-body",linux/"lean-c-body")
    add("Linux/Body.field64",linux/"Body.field64")
    a,b=[json.loads(files["Evidence/"+k+"/Runtime.json"]) for k in ("Windows","Linux")]
    require(a["counts"]==b["counts"] and a["counts"]["trials"]==35356*6 and
            a["variants"]==4 and b["variants"]==2 and len(a["blocks"])==len(b["blocks"])==144,
            "runtime results")
    for i in range(144):
        x,y=a["blocks"][i],b["blocks"][i]
        for k in ("index","functions","original","table","counts","output"):
            require(x[k]==y[k],(k,i))
        if 69<=i<73:
            key=f"{i:03d}"
            add("Example/Success"+key+".txt",(x["output"]+"\n").encode())
            for k in ("Direct","Recovered","Control0","Control1"):
                name="Windows/"+k+key+".exe"
                add(name,native/name)
                require(digest(files[name])==x[k],name)
                if k in ("Direct","Recovered"):
                    name="Linux/"+k+key
                    add(name,native/name)
                    require(digest(files[name])==y[k],name)
    for k in ("Body.tsv","Inputs.json","Source.bin"):
        add("C/"+k, inputs/k)
    require(digest(files["C/Source.bin"])==CAPTURE,"raw input")
    data=json.loads(files["C/Inputs.json"])
    require(digest(files["C/Body.tsv"])==data["table"],"function index")
    require(digest((results/"Results.json").read_bytes())==RESULTS,"objects")
    hashes=json.loads(files["Evidence/Windows/Results.json"])["hashes"]
    lines=[]
    for idx in range(70):
        code=f"{idx:03d}"
        key=f"C/C{code}.bin"
        add(key,inputs/Path(key).name)
        row=[code,digest(files[key])]
        require(row[1]==data["batches"][idx][-1],key)
        for target in ("coff","elf"):
            for ext in ("obj","asm"):
                name=target+code+"."+ext
                payload=(results/name).read_bytes()
                require(digest(payload)==hashes[name],name)
                row.append(hashes[name])
                if idx==31:
                    add("Example/"+target+(".s" if ext=="asm" else ".o"),list(unpack(payload))[183])
            if idx==31:
                for ext in ("field64","txt"):
                    add("Example/"+target+"."+ext,native/(target+"."+ext))
        lines.append(" ".join(row))
    add("Batches.txt",("\n".join(lines)+"\n").encode())
    add("Quick.txt",("\n".join(lines[i] for i in (0,31,69))+"\n").encode())
    sample=list(unpack(files["C/C031.bin"]))[183]
    require(b"lp_mathlib_AddConstMap_mkFract___redArg(" in sample,"example")
    add("Example/Input.c",sample)
    invalid=sample.replace(b"lean_closure_set(v___f_472_, 0,",b"lean_closure_set(v___f_472_, 5,")
    require(invalid!=sample,"mutant")
    add("Example/Invalid.c",invalid)
    for name in ("Win7-Test.cmd", "Win7-Full.cmd", "Pick.cmd", "Linux.sh", "README.txt"):
        s = (template/name).read_text("utf8")
        checks = [f'call :check "{k.replace("/", chr(92))}" {digest(files[k])} || goto done'
                  for k in sorted(files) if (k.startswith("Windows/") or k.startswith("Example/") or k=="Linux/Body.field64")
                  and not k.endswith("/VerifyAssembly.exe")]
        s = s.replace("@WINCHECK@", "\n".join(checks))
        s = re.sub(r"@([\w_./-]+)@", lambda m: digest(files[m[1]]), s)
        if name.endswith(".cmd"):
            s = s.replace("\n", "\r\n")
            require(s.isascii(), name)
        add(name, s.encode())
    return files


def package(win, linux, tools, native, inputs, results, inventory, page, destination):
    files = assets(win, linux, tools, native, inputs, results, inventory, page)
    pins = json.loads((ROOT / "tests/body/kit/pins.json").read_bytes())
    require({k: digest(v) for k, v in files.items()} == pins, "unexpected input hashes")
    files["SHA256SUMS.txt"] = "".join(pins[k]+"  "+k+"\n" for k in sorted(files)).encode()
    require(len(set(k.lower() for k in files)) == len(files), "portable path collision")
    with zipfile.ZipFile(destination, "x") as z:
        for k in sorted(files):
            executable = k == "Linux.sh" or (k.startswith("Linux/") and not k.endswith(".field64"))
            f = zipfile.ZipInfo("LeanAsm-Body/"+k, (2027, 1, 2, 0, 0, 0))
            f.create_system = 3
            f.external_attr = (0o100755 if executable else 0o100644) << 16
            z.writestr(f, files[k], zipfile.ZIP_DEFLATED, compresslevel=6)
    print("PASS", len(files), destination.stat().st_size, digest(destination.read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in "win linux tools native inputs results inventory page destination".split():
        p.add_argument(key, type=Path)
    package(**vars(p.parse_args()))
