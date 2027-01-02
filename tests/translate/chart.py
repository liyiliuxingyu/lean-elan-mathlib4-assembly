#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Create the offline chart from byte-compared runs of all six executables."""
import argparse
import json
from pathlib import Path
import re
from build_shift import ROOT, SAMPLE, digest, require, cases, save


def read(p):
    return json.loads(p.read_bytes())


def verify(record,fmt,kind):
    require(record["format"]==fmt and record["mode"]==("shift" if kind=="Shift" else "standalone"),kind)
    target=record["translate"]
    require(target["number"]==3290 and target["length"]==(208 if fmt=="coff" else 224),target)
    sites=record["caller"]["sites"]
    require(len(sites)==(2 if kind=="Shift" else 1),sites)
    for site in sites:
        code=bytes.fromhex(site["machine"])
        require(len(code)==5 and code[0]==232 and site["destination"]==target["address"] and
                int(site["pc"],16)+5+int.from_bytes(code[1:],"little",signed=True)==int(target["address"],16),site)


def render(win,linux,full,example,dest):
    t=ROOT/"tests/translate/kit"
    pane=(t/"Panel.html.in").read_text("utf8")
    c=(example/"Input.c").read_bytes()
    require(digest(c)==SAMPLE,"Mathlib sample")
    lean=(ROOT/"examples/TranslatedSquare.lean").read_text("utf8")
    values={"lean":lean,"c":c.decode(),"samples":[]}
    parsed=[]
    record_re=re.compile(rb"a = (-?\d+), x = (-?\d+), \(x-a\)\^2 = (\d+)\n")
    for j,(args,truth,rc) in enumerate(cases()):
        paths=[folder/f"{k}{j}.out" for folder in (win,linux) for k in ("Object","Listing")]
        paths.extend(full/fmt/f"Shift{j}.out" for fmt in ("coff","elf"))
        require(all(p.read_bytes()==truth for p in paths),("trial",j))
        for line in paths[0].read_bytes().splitlines(keepends=True):
            match=record_re.fullmatch(line)
            require(match,"output line")
            a,x,y=map(int,match.groups())
            require((x-a)**2==y and abs(a)<=23170 and abs(x)<=23170,line)
            values["samples"].append((a,x,y))
        parsed.append([j,rc,len(truth.splitlines()),digest(truth)])
    require(len(parsed)==14 and len(values["samples"])==528,"trial inventory")
    for fmt,d,suffix in [("coff",win,".exe"),("elf",linux,"")]:
        table=read(d/"Build.json")
        require(table["trials"]==parsed==read(full/fmt/"Trials.json"),fmt)
        listing=(d/"Translation.s").read_bytes()
        require(listing==(example/(fmt+".s")).read_bytes(),fmt)
        part=values[fmt]={"asm":listing.decode()}
        for kind in ["Object","Listing","Shift"]:
            if kind=="Shift":
                ref=read(full/fmt/"Shift.json")
            else:
                ref=read(d/("Audit"+kind)/"Results.json")
                name=kind+suffix
                require(ref["image"]==table["hashes"][name]==digest((d/name).read_bytes()),kind)
            verify(ref,fmt,kind)
            part[kind]=ref
    payload=json.dumps(values,sort_keys=True,ensure_ascii=True,separators=(",",":")).replace("<",r"\u003c")
    for key,b in [("CSS",(t/"Panel.css").read_text("utf8")),("JS",(t/"Panel.js").read_text("utf8")),("DATA",payload)]:
        require(pane.count("@@"+key+"@@")==1,key)
        pane=pane.replace("@@"+key+"@@",b.rstrip())
    save(dest,pane.encode())
    print("PASS",dest,len(values["samples"]),digest(dest.read_bytes()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("win","linux","full","example","dest"):
        p.add_argument(k,type=Path)
    render(**vars(p.parse_args()))
