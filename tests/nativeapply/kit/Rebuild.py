#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Optional offline source rebuild inside the extracted kit. Requires Python 3.10+, GNU as and ld."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/"Source/tests/nativeapply"))
from build import build


def check(ok,info):
    if not ok:
        raise ValueError(info)


def replay(out,prefix):
    out=out.resolve()
    out.mkdir(parents=True)
    windows=os.name=="nt"
    target="coff" if windows else "elf"
    platform="Windows" if windows else "Linux"
    suffix=".exe" if windows else ""
    tools=root/platform
    for line in (root/"SHA256SUMS.txt").read_text("ascii").splitlines():
        h,name=line.split("  ",1)
        p=(root/name).resolve()
        check(root in p.parents and sha256(p.read_bytes()).hexdigest()==h,name)
    compiler=tools/("lean-c-apply"+suffix)
    objects=out/"Objects"
    objects.mkdir()
    hashes=json.loads((root/"Results.json").read_bytes())["hashes"]
    for i in range(19):
        key=f"{i:03d}"
        source=root/f"C/C{key}.batch"
        obj=objects/f"{target}{key}.obj"
        listing=obj.with_suffix(".asm")
        for option,a,b in [("--batch-"+target,source,obj),("--batch-recover",obj,listing)]:
            subprocess.run([compiler,option,a,b],cwd=out,check=True,timeout=180)
            check(sha256(b.read_bytes()).hexdigest()==hashes[b.name],b.name)
    print("PASS 9663 objects and listings",target,flush=True)
    dest=out/"Native"
    build(root/"C",objects,dest,prefix,tools/("lean-fieldview"+suffix))
    expected=json.loads((tools/"Build.json").read_bytes())
    actual=json.loads((dest/"Build.json").read_bytes())
    check(actual==expected,("build differs from the release toolchain",actual))
    print("PASS all 8 runtime and driver files match the release")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path,help="new output directory")
    parser.add_argument("--prefix",default="",help="GNU binutils prefix")
    replay(**vars(parser.parse_args()))
