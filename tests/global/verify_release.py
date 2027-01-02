#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Validate the portable download and reconstruct both published sets of link targets."""
from collections import Counter
import argparse
import csv
import io
import json
from pathlib import Path
from struct import pack_into
import zipfile

from cases_global import digest, require, frame, unpack, records
from verify_global import INDEX, TOTAL, check, recipe
from linked_global import RESULTS

ROOT = Path(__file__).resolve().parent


def rows(b):
    return csv.DictReader(io.StringIO(b.decode("utf8")), delimiter="\t")


def verify(package, objects):
    manifest = json.loads((ROOT/"results.json").read_bytes())
    pins = json.loads((ROOT/"kit/pins.json").read_bytes())
    require(digest(package.read_bytes()) == manifest["kit"]["sha256"], "archive")
    with zipfile.ZipFile(package) as z:
        prefix = "LeanAsm-Global/"
        wanted = {prefix+k for k in [*pins, "SHA256SUMS.txt"]}
        require(len(z.infolist()) == len(wanted) and set(z.namelist()) == wanted, "inventory")
        files = {k: z.read(prefix+k) for k in pins}
        require({k:digest(b) for k,b in files.items()} == pins, "file contents")
        require(z.read(prefix+"SHA256SUMS.txt") == "".join(
            pins[k]+"  "+k+"\n" for k in sorted(pins)).encode(), "manifest")
    data = list(records(files["C/Capture.bin"]))
    require(pins["C/Global.tsv"] == INDEX and pins["Results.json"] == RESULTS, "inputs")
    require(files["Results.json"] == (objects/"Results.json").read_bytes(), "compiler results")
    hashes = json.loads(files["Results.json"])["hashes"]
    first = None
    for osname, target in (("Windows","coff"),("Linux","elf")):
        key = "Evidence/"+osname+"/"
        image = json.loads(files[key+"Images.json"])
        archive = json.loads(files[key+"Archive.json"])
        require(archive == manifest["libraries"][target], target)
        require(image == manifest["images"][target], target)
        require(digest(files[key+"Verified.tsv"]) == image["Live"]["table"], "address table")
        trace, end = files[key+"Execution.txt"].decode("ascii").splitlines()
        require(len(trace) == TOTAL and end == "PASS 15011 global accessors, 30022 calls", "execution")
        require(Counter(trace) == {"V":7265,"L":79,"0":4830,"1":2837}, "observations")
        require(first is None or trace == first, "cross-host observations")
        first = trace
        audit = list(rows(files[key+"Verified.tsv"]))
        require(len(audit) == TOTAL, "all entries")
        active = set()
        stats = Counter()
        for block in range(30):
            block_id = f"{block:03d}"
            def batch(ext):
                name = target+block_id+"."+ext
                b = (objects/name).read_bytes()
                require(digest(b) == hashes[name], name)
                return unpack(b)
            c = files["C/C"+block_id+".bin"]
            require(digest(c) == hashes["C"+block_id+".bin"], "functions")
            for j, (src,obj,asm) in enumerate(zip(unpack(c),batch("obj"),batch("asm"),strict=True)):
                i = block*512+j
                _, _, _, name, kind, x, _, _, raw = data[i]
                require(src == raw and trace[i] in {"value":"V","load":"L","once":"01"}[kind], i)
                if kind == "once":
                    require(x not in active or trace[i] == "1", ("shared cell", i))
                    active.add(x)
                plan = name, kind, x
                check(plan, target == "elf", obj, asm)
                code, fixups = recipe(plan, target == "elf")
                code = bytearray(code)
                record = audit[i]
                address = int(record["address"],16)
                require(i == int(record["number"]) and int(record["bytes"]) == len(code), i)
                for (pos,_), dest in zip(fixups, record["targets"].split(","), strict=True):
                    pack_into("<i",code,pos,int(dest,16)-address-pos-4)
                    stats["relocations"] += 1
                require(digest(code) == record["sha256"], (osname,i))
                stats["functions"] += 1
                stats["bytes"] += len(code)
                stats[kind] += 1
        require(len(active) == 5226 and stats == image["Live"]["counts"], stats)
        for sample in ("Mathlib","Binomial","Shift","Dispatch"):
            b = files[key+sample+".tsv"]
            require(digest(b) == image[sample]["table"], sample)
            ids = [int(r["number"]) for r in rows(b)]
            require(ids == sorted(set(ids)) and all(0 <= i < TOTAL for i in ids), sample)
            require(len(ids) == image[sample]["counts"].get("functions",0), sample)
        print("PASS",osname,dict(stats))
    print("PASS",len(files)+1,"files and two runtime traces")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("package", type=Path)
    p.add_argument("objects", type=Path)
    verify(**vars(p.parse_args()))
