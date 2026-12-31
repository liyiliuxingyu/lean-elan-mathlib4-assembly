#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Select and type-check single-call integral wrappers in the pinned C corpus."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"call"))
from cases_call import walk, V, CALL, DEC, RET, save, digest, frame, require

TYPES = {"lean_object*": "o", "uint8_t": "b", "uint16_t": "w", "uint32_t": "d",
         "uint64_t": "q", "size_t": "s"}
CNAME = {v:k for k,v in TYPES.items()}
T = r"(lean_object\s*\*|(?:uint(?:8|16|32|64)_t|size_t)\b)"
NAME = r"(lp?_\w{1,2045})"
TOP = (r"LEAN_EXPORT\s+"+T+r"\s*"+NAME+r"\s*\(([^()]*)\)\s*\{\s*")
HEADER = re.compile(TOP+r"_start\s*:\s*\{\s*([^{}]+)\s*\}\s*\}\s*", re.ASCII)
SIG = re.compile(TOP, re.ASCII)
DECL = re.compile(T+r"\s*("+V+r")", re.ASCII)
UNBOX = re.compile(r"("+V+r")\s*=\s*lean_unbox(_uint32|_usize|_uint64)?\s*\(\s*("+V+r")\s*\)", re.ASCII)
BOX = re.compile(r"("+V+r")\s*=\s*lean_box(_uint32)?\s*\(\s*("+V+r")\s*\)", re.ASCII)
CONV = {None:"bw", "_uint32":"d", "_uint64":"q", "_usize":"s"}
CAST = {"b":1, "w":2, "d":3, "s":4, "q":4}


def dtype(v):
    return TYPES[re.sub(r"\s", "", v)]


def signature(m):
    params = {}
    if m[3].strip():
        for part in m[3].split(","):
            decl = DECL.fullmatch(part.strip())
            if not decl or decl[2] in params or len(params) >= 32:
                return None
            params[decl[2]] = dtype(decl[1])
    return dtype(m[1]), params


def parse(text):
    if not 0 < len(text) <= 65536 or not text.isascii() or "\0" in text:
        return
    m = HEADER.fullmatch(text.strip())
    if not m or len(m[2]) > 2047:
        return
    f = signature(m)
    if not f:
        return
    result, params = f
    lines = [s.strip() for s in m[4].split(";")]
    if len(lines) < 4 or lines.pop():
        return
    local = {}
    while lines and (v := DECL.fullmatch(lines[0])):
        if v[2] in params or v[2] in local or len(local) >= 34:
            return
        local[v[2]] = dtype(v[1])
        lines.pop(0)
    if not lines or not local:
        return
    names = list(params)
    assigned = {}
    types = params.copy()
    early, late = [], []
    released = set()
    converted = set()
    while lines:
        if u := UNBOX.fullmatch(lines[0]):
            out, kind, src = u.groups()
            if (out not in local or local[out] not in CONV[kind] or src not in params
                    or params[src] != "o" or src in released or src in converted
                    or out in types or len(assigned) >= 32):
                return
            assigned[out] = 32 + len(assigned)
            types[out] = local[out]
            converted.add(src)
            early.append(CAST[local[out]]*32 + names.index(src))
        elif r := DEC.fullmatch(lines[0]):
            src = r[2]
            if src in released or src not in params or params[src] != "o":
                return
            released.add(src)
            early.append((6 if r[1] else 5)*32 + names.index(src))
        else:
            break
        lines.pop(0)
    if len(lines)<2 or not (c := CALL.fullmatch(lines.pop(0))):
        return
    output, target, fields = c.groups()
    if (output in types or output not in local or m[2]==target
            or len(target)>2047 or target=="lp_"):
        return
    slots = []
    args = ""
    if fields.strip():
        for token in fields.split(","):
            field = token.strip()
            if field not in types or field in released or len(slots)>=32:
                return
            slots.append(assigned[field] if field in assigned else names.index(field))
            args += types[field]
    while lines and (r := DEC.fullmatch(lines[0])):
        src = r[2]
        if src in released or src not in params or params[src] != "o":
            return
        released.add(src)
        late.append((32 if r[1] else 0) + names.index(src))
        lines.pop(0)
    wrap = 0
    target_return = local[output]
    if lines and (r := BOX.fullmatch(lines[0])):
        if (r[3] != output or local.get(r[1]) != "o" or r[1] in types
                or target_return not in ("d" if r[2] else "bw")):
            return
        wrap = CAST[target_return]
        output = r[1]
        lines.pop(0)
    if (len(lines)!=1 or not (ret := RET.fullmatch(lines[0])) or ret[1] != output
            or local[output] != result or len(local)!=len(assigned)+1+bool(wrap)):
        return
    ins = "".join(params.values())
    if not set(result+ins+target_return+args)-{"o"} and not assigned:
        return
    return m[2], result+ins, target, target_return+args, tuple(early), tuple(slots), tuple(late), wrap


PRIOR = ["9dfec5bc6ef2634056b28ee7e92c2f6600fd4b26a1dcb1d9f3f70037d9918039",
         "d94cafdf93a65f5da7fe6de0b8da1645da9c446d071de694f912d3f75c61057f",
         "a5b82bf5601767e1efaedc7dd76d9debbb93999e5da01ce42b9f1ef146beb718"]


def rows(path):
    with path.open(encoding="utf8", newline="") as f:
        yield from csv.DictReader(f, delimiter="\t")


def seq(vals):
    return ",".join(map(str,vals))


def survey(ir, index, leaf, calls, make, out):
    out.mkdir(parents=True)
    earlier = {}
    for i, path in enumerate([leaf, calls, make]):
        require(digest(path.read_bytes())==PRIOR[i],path)
        for r in rows(path):
            k = r["symbol" if i==0 else "name"]
            require(k not in earlier,k)
            earlier[k] = (path.stem,r["number"])
    require(len(earlier)==227818,len(earlier))
    signatures = {}
    freq = Counter()
    select = []
    for mod,group,sym,b in walk(ir,index):
        name = sym.decode("ascii")
        freq[name]+=1
        unit = b.decode("ascii","replace")
        m = SIG.match(unit)
        if m and (sig := signature(m)):
            require(m[2]==name, name)
            signatures[name] = (sig[0]+"".join(sig[1].values()), mod)
        if name not in earlier and (item := parse(unit)):
            require(name==item[0], name)
            select.append((group, mod, item, b))
    report = Counter(examined=sum(freq.values()), grammar=len(select))
    require(report["examined"]==517741, report)
    inputs, omit = [], []
    for g,mod,plan,b in select:
        name,ins,t,abi,pre,args,post,box = plan
        if freq[name]!=1 or freq[t]!=1:
            omit.append([mod, name, t, "ambiguous"])
            continue
        require(signatures[name]==(ins,mod),name)
        require(t in signatures and signatures[t][0]==abi, (name,t,abi))
        require(name not in earlier, name)
        report[g]+=1
        report["external_module"]+=mod!=signatures[t][1]
        report["boxed_results"]+=bool(box)
        report["post_drops"]+=len(post)
        report["early_drops"]+=sum(k>=160 for k in pre)
        report["operand_conversions"]+=sum(k<160 for k in pre)
        report["unbox_8"]+=sum(k//32==1 for k in pre)
        report["unbox_16"]+=sum(k//32==2 for k in pre)
        report["unbox_32"]+=sum(k//32==3 for k in pre)
        report["unbox_64"]+=sum(k//32==4 for k in pre)
        report["stack_win"]+=len(ins)>5 or len(abi)>5
        report["stack_elf"]+=len(ins)>7 or len(abi)>7
        inputs.append((g,mod,plan,b))
    ids = {v[2][0]:i for i,v in enumerate(inputs)}
    require(len(ids)==len(inputs), "name collision")
    require(len(omit)==2 and len(inputs)==57250, (len(omit),len(inputs)))
    report["ambiguous"] = len(omit)
    report["selected"] = len(inputs)
    report["modules"] = len({v[1] for v in inputs})
    report["targets"] = len({v[2][2] for v in inputs})
    report["distinct_lowered"] = len(inputs)+len(earlier)
    with (out/"Mix.tsv").open("x",encoding="utf8",newline="") as f:
        w = csv.writer(f, delimiter="\t",lineterminator="\n")
        w.writerow("number group module name signature target abi early arguments drops box link next c_sha256".split())
        for i,(g,mod,plan,b) in enumerate(inputs):
            name,ins,t,abi,pre,args,post,box = plan
            typ,num = earlier.get(t,("Mix",ids[t]) if t in ids else ("external",""))
            report["target_"+typ]+=1
            w.writerow([i,g,mod,name,ins,t,abi,seq(pre),seq(args),seq(post),box,typ,num,digest(b)])
    for j in range(0,len(inputs),512):
        save(out/f"C{j//512:03d}.batch", b"".join(frame(r[3]) for r in inputs[j:j+512]))
    save(out/"Stats.json",(json.dumps(report,sort_keys=True,indent=2)+"\n").encode())
    save(out/"Ambiguous.json",(json.dumps(omit,indent=2)+"\n").encode())
    print("PASS",len(inputs),digest((out/"Mix.tsv").read_bytes()))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ["ir","index","leaf","calls","make","out"]:
        cli.add_argument(k,type=Path)
    survey(**vars(cli.parse_args()))
