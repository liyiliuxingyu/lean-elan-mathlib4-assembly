#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Offline rebuild for x86-64 with Python 3.10+ and GNU binutils."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

root=Path(__file__).resolve().parent


def reproduce(out,prefix):
    for line in (root/"SHA256SUMS.txt").read_text("ascii").splitlines():
        h,key=line.split("  ",1)
        p=(root/key).resolve(strict=True)
        if root not in p.parents or hashlib.sha256(p.read_bytes()).hexdigest()!=h:
            raise ValueError(key)
    sys.path.insert(0,str(root/"Source/tests/translate"))
    from build_shift import build,require
    folder=root/("Windows" if os.name=="nt" else "Linux")
    build(folder,root/"Example/Input.c",out,prefix)
    actual=json.loads((out/"Build.json").read_bytes())
    reference=json.loads((folder/"Build.json").read_bytes())
    require(actual==reference,("build differs from release",actual))
    print("PASS - all four objects, fields, assembly listing and both programs match the release")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path,help="new build directory")
    parser.add_argument("--prefix",default="",help="GNU binutils prefix")
    reproduce(**vars(parser.parse_args()))
