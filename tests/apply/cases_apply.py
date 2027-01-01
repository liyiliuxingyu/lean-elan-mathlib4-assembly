#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Select Lean-generated pointer functions that apply one or more closures."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"call"))
from cases_call import walk, digest, save, require, frame
from cases import HEADER, V, RET, DECL, unpack

LIT = r"(0|[1-9]\d{0,2})"
BOX = re.compile(r"lean_box\s*\(\s*"+LIT+r"\s*\)", re.ASCII)
GET = re.compile(r"lean_ctor_get\s*\(\s*("+V+r")\s*,\s*"+LIT+r"\s*\)", re.ASCII)
HOLD = re.compile(r"lean_(inc|inc_ref|dec|dec_ref)\s*\(\s*("+V+r")\s*\)", re.ASCII)
SET = re.compile(r"("+V+r")\s*=\s*(.*)", re.ASCII | re.DOTALL)
APPLY = re.compile(r"lean_apply_([1-9]|1[0-6])\s*\((.*)\)", re.ASCII | re.DOTALL)


class Unsupported(Exception):
    pass


def accept(valid):
    if not valid:
        raise Unsupported


def parse(src):
    try:
        return plan(src)
    except Unsupported:
        return None


def plan(src):
    accept(0 < len(src) <= 65536 and src.isascii() and b"\0" not in src)
    m = HEADER.fullmatch(src.decode("ascii").strip())
    accept(m and len(m[1]) <= 2047 and m[1].startswith(("l_","lp_")))
    refs, local, owner = {}, {}, {}
    immortal = set()
    if m[2].strip():
        for param in m[2].split(","):
            a = DECL.fullmatch(param.strip())
            accept(a and a[1] not in local and len(local) < 32)
            refs[len(local)] = 1
            local[a[1]] = len(local)
    argc = len(local)
    items = [s.strip() for s in m[3].split(";")]
    accept(not items.pop() and len(items) >= 2)
    pos = 0
    while pos < len(items) and (d := DECL.fullmatch(items[pos])):
        accept(d[1] not in local and pos < 32)
        local[d[1]] = None
        pos += 1
    result = RET.fullmatch(items[-1])
    accept(result)
    seq = []
    calls = moves = 0

    def output(parent=None, immediate=False):
        k = 32+len(refs)-argc
        accept(k < 64)
        refs[k] = int(parent is None)
        owner[k] = parent
        if immediate:
            immortal.add(k)
        return k

    def read(v):
        k = local.get(v)
        accept(k is not None)
        p = k
        while not refs[p] and p not in immortal:
            p = owner.get(p)
            accept(p is not None)
        return k

    def consume(k):
        if k not in immortal:
            accept(refs[k] > 0)
            refs[k] -= 1

    def constant(a):
        n = int(a[1])
        accept(n < 256)
        seq.append(("box", n))
        return output(immediate=True)

    for item in items[pos:-1]:
        if h := HOLD.fullmatch(item):
            k = read(h[2])
            accept(not h[1].endswith("_ref") or k not in immortal)
            seq.append((h[1], k))
            if h[1].startswith("inc"):
                refs[k] += 1
            else:
                consume(k)
            continue
        left = SET.fullmatch(item)
        accept(left and left[1] in local and local[left[1]] is None)
        text = left[2].strip()
        if b := BOX.fullmatch(text):
            dest = constant(b)
        elif g := GET.fullmatch(text):
            k = read(g[1])
            accept(k not in immortal and int(g[2]) < 255)
            seq.append(("get", k, int(g[2])))
            dest = output(k)
        else:
            app = APPLY.fullmatch(text)
            accept(app)
            args = [s.strip() for s in app[2].split(",")]
            accept(len(args) == 1 + int(app[1]))
            slots = [constant(b) if (b := BOX.fullmatch(v)) else read(v) for v in args]
            accept(slots[0] not in immortal)
            for k in slots:
                consume(k)
            calls += 1
            moves += len(slots)
            seq.append(("apply", *slots))
            dest = output()
        local[left[1]] = dest
    accept(calls and moves <= 80 and len(seq) < 48 and None not in local.values())
    k = read(result[1])
    consume(k)
    seq.append(("return", k))
    return m[1], argc, seq


def survey(ir, index, out):
    out.mkdir(parents=True)
    report = Counter()
    seen = Counter()
    rows = []
    for mod,group,symbol,body in walk(ir,index):
        report["corpus"] += 1
        seen[symbol] += 1
        if b"lean_apply_" not in body:
            continue
        report["with_apply"] += 1
        rec = parse(body)
        if rec:
            require(rec[0].encode() == symbol, mod)
            rows.append((mod,group,rec,body))
    require(report["corpus"] == 517741, report)
    chosen = [row for row in rows if seen[row[2][0].encode()] == 1]
    report["name_collisions"] = len(rows) - len(chosen)
    report["selected"] = len(chosen)
    report["modules"] = len({q[0] for q in chosen})
    with (out/"Apply.tsv").open("x",encoding="utf8",newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow("number group module name args steps arities gets increments drops boxes c_sha256".split())
        for i,(mod,group,(name,argc,actions),body) in enumerate(chosen):
            c = Counter(a[0] for a in actions)
            arities = [len(a)-2 for a in actions if a[0] == "apply"]
            drops = c["dec"]+c["dec_ref"]
            incs = c["inc"]+c["inc_ref"]
            report[group] += 1
            report["several_calls"] += len(arities) > 1
            report["calls"] += len(arities)
            report["max_calls"] = max(report["max_calls"],len(arities))
            report["max_arity"] = max(report["max_arity"],max(arities))
            report["max_args"] = max(report["max_args"],argc)
            report["max_steps"] = max(report["max_steps"],len(actions))
            report["stack_win64"] += argc>4 or max(arities)>3
            report["stack_sysv"] += argc>6 or max(arities)>5
            report["increments"] += incs
            report["drops"] += drops
            report["projections"] += c["get"]
            report["boxes"] += c["box"]
            w.writerow([i,group,mod,name,argc,len(actions),",".join(map(str,arities)),
                        c["get"],incs,drops,c["box"],digest(body)])
    for i in range(0,len(chosen),512):
        save(out/f"C{i//512:03d}.batch",b"".join(frame(q[3]) for q in chosen[i:i+512]))
    save(out/"Stats.json",(json.dumps(report,sort_keys=True,indent=2)+"\n").encode())
    print("PASS",len(chosen),digest((out/"Apply.tsv").read_bytes()))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("ir","index","out"):
        cli.add_argument(k,type=Path)
    survey(**vars(cli.parse_args()))
