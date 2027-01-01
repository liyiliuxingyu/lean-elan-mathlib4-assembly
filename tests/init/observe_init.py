#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Prepare a local probe table and check all five snapshots of the selected library."""
import argparse
import json
from pathlib import Path
import re
from verify_image import digest, require, save

OUTPUT="0fa27f3734401d77822e306c41ad19cc4be2ca313f566c37d968c50e074bd71a"


def keys(directory):
    rows=[]
    for line in (directory/"Verified.tsv").read_bytes().splitlines():
        i,n,address,guard=line.split(b"\t")
        require(i.isdigit() and address.isdigit() and guard.isdigit(),i)
        require(re.fullmatch(rb"(?:meta_|runtime_)?initialize_[a-zA-Z0-9_]+",n),n)
        rows.append((i,n))
    ids=[int(i) for i,n in rows]
    require(len(rows)==33402 and sorted(set(ids))==ids and len({n for i,n in rows})==len(ids),"keys")
    return rows


def generate(verified,inc):
    table=keys(verified)
    save(inc,b"".join(b".long "+name+b" - .\n" for i,name in table))
    print("PASS",len(table),digest(inc.read_bytes()))


def audit(verified,probe,trace,graph,out):
    table=keys(verified)
    require(table==keys(probe),"the observer has a different symbol set")
    raw=trace.read_bytes()
    records=raw.splitlines()
    require(len(records)==5 and raw.endswith(b"\n"),"snapshots")
    seq=[]
    for line in records:
        require(len(line)==len(table) and set(line)<=set(b"10"),"snapshot shape")
        seq.append({n for (i,n),c in zip(table,line,strict=True) if c==49})
    require(not seq[0] and seq[1]==seq[2] and seq[2]<seq[3] and seq[3]==seq[4],"reentry")
    require(list(map(len,seq))==[0,6994,6994,33402,33402],"guard counts")
    known=(graph/"Visit.txt").read_bytes()
    require(digest(known)=="e12f8e198dc77fa882cedc674d2bc31692bee2c5d4020cc7434b5d2cbfdedc66","visit file")
    visited=set(known.splitlines())
    require(len(visited)==32448 and visited<=seq[3],"visited subset")
    report=dict(counts=list(map(len,seq)),from_graph=len(visited),additional=len(seq[3]-visited),
                missing=len(visited-seq[3]),sha256=digest(b"\n".join(records)+b"\n"))
    body=b"".join(i+b"\t"+n+b"\t"+b"".join(b"1" if n in s else b"0" for s in seq)+b"\n" for i,n in table)
    require(digest(body)==OUTPUT,"per-function history")
    out.mkdir(parents=True)
    save(out/"Guard-Counts.json",(json.dumps(report,sort_keys=True,indent=2)+"\n").encode())
    save(out/"Observed.tsv",body)
    print("PASS",report,digest(body))


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    sub=a.add_subparsers(required=True)
    for fn,names in [(generate,"verified inc"),(audit,"verified probe trace graph out")]:
        cli=sub.add_parser(fn.__name__)
        cli.set_defaults(action=fn)
        for name in names.split():
            cli.add_argument(name,type=Path)
    args=vars(a.parse_args())
    args.pop("action")(**args)
