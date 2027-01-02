#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Extract straight-line object functions from the pinned Lean-generated C release."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import struct
import sys


def require(ok, name):
    if not ok:
        raise ValueError(name)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def save(p, b):
    with p.open("xb") as f:
        f.write(b)


def frame(b):
    return struct.pack("<I", len(b)) + b


def unpack(b):
    i = 0
    while i < len(b):
        n, = struct.unpack_from("<I", b, i)
        i += 4
        require(0 < n <= len(b) - i, "bad length")
        yield b[i:i+n]
        i += n


CAPTURE = "4ee95de7d65cf047a8b2f3ff67da5234962c726e1b5430bea57ca18e6547279a"
SELECTION = "418ae574262f85da2910bec18f107a1948591ee062e315fc3281091659d8e8b3"
GROUPS = {"LeanSDK":14784, "Packages":1267, "Mathlib":19305}
COUNT = 35356
BATCHES = 70
V=r'v_\w+'
def expressions():
    v='('+V+')'
    return [
        ('get',v+r' = lean_ctor_get\('+v+r', (\d+)\)'),
        ('box',v+r' = lean_box\((\d+)\)'),
        ('inc',r'lean_inc\('+v+r'\)'),
        ('dec',r'lean_dec\('+v+r'\)'),
        ('inc_ref',r'lean_inc_ref\('+v+r'\)'),
        ('dec_ref',r'lean_dec_ref\('+v+r'\)'),
        ('const',v+r' = \(\(lean_object\*\)\((lp?_\w+)\)\)'),
        ('addr',v+r' = (lp?_\w+)'),
        ('once',v+r' = lean_obj_once\(&(lp?_\w+), &(lp?_\w+), (_init_\w+)\)'),
        ('apply',v+r' = lean_apply_(\d+)\(([^()]*)\)'),
        ('call',v+r' = (lp?_\w+)\(([^()]*)\)'),
        ('clos',v+r' = lean_alloc_closure\(\(void\*\)\((\w+)\), (\d+), (\d+)\)'),
        ('set',r'lean_closure_set\('+v+r', (\d+), '+v+r'\)'),
        ('nat',v+r' = lean_unsigned_to_nat\((\d+)u?\)'),
        ('ctor',v+r' = lean_alloc_ctor\((\d+), (\d+), (\d+)\)'),
        ('field',r'lean_ctor_set\('+v+r', (\d+), '+v+r'\)'),
        ('n',r'lean_inc(_ref)?_n\('+v+r', (\d+)\)'),
    ]

SIMPLE = re.compile(rb'LEAN_EXPORT lean_object\* (lp?_\w+)\(([^()]*)\)\{\s*_start:\s*\{\s*([^{}]*)\s*\}\s*\}\s*',re.ASCII)
PARAM = re.compile(r'lean_object\* ('+V+')',re.ASCII)
RETURN = re.compile(r'return ('+V+r')',re.ASCII)
CODES = [(k,re.compile(r,re.ASCII)) for k,r in expressions()]


def parse(raw, name):
    m = SIMPLE.fullmatch(raw.strip())
    require(m and m[1] == name, name)
    params = m[2].decode().split(", ") if m[2] else []
    args = [PARAM.fullmatch(k)[1] for k in params]
    lines = [s.strip() for s in m[3].decode().split(";") if s.strip()]
    ops, locals_ = [], []
    for line in lines[:-1]:
        var = PARAM.fullmatch(line)
        if var:
            locals_.append(var[1])
            continue
        for kind, pat in CODES:
            row = pat.fullmatch(line)
            if row:
                break
        require(row, (name, line))
        values = list(row.groups())
        if kind in ("apply","call"):
            values[2] = values[2].split(", ") if values[2] else []
            require(all(re.fullmatch(V,x,re.ASCII) for x in values[2]), line)
            if kind=="apply":
                require(1 <= int(values[1]) <= 16 and len(values[2])==1+int(values[1]), line)
        ops.append([kind,*values])
    require(len(set(args+locals_)) == len(args)+len(locals_) <= 192, name)
    require(len(args)<=32 and 0<len(ops)<=256, name)
    return dict(args=args,locals=locals_,ops=ops,result=RETURN.fullmatch(lines[-1])[1])


def declaration(x):
    return b"static const lean_object* "+x+b" = (const lean_object*)&"+x+b"_value;"


def prototypes(lines):
    result = {}
    for line in lines:
        if not line.startswith((b"LEAN_EXPORT lean_object* ", b"lean_object* ", b"static lean_object* ")):
            continue
        prefix, sep, rest = line.partition(b"(")
        if not sep or b")" not in rest:
            continue
        name = prefix.split()[-1]
        if name.startswith((b"l_",b"lp_")):
            params = rest.split(b")",1)[0]
            result[name] = [] if params in (b"",b"void") else params.split(b", ")
    return result


def qualify(lines, decl, plan, stats):
    pre = {}
    for k,*v in plan["ops"]:
        if k not in ("once","const","call","addr","clos"):
            continue
        x = v[1].encode()
        if k=="const":
            if declaration(x) in lines:
                pre[x] = declaration(x)
            else:
                prefix = b"LEAN_EXPORT const lean_object* "+x+b" = (const lean_object*)&"
                require(any(line.startswith(prefix) and line.endswith(b"_value;") for line in lines),x)
                stats["exported_cast"]+=1
        elif k=="addr":
            require(any(a+b" lean_object* "+x+b";" in lines for a in (b"extern", b"LEAN_EXPORT")), x)
        elif k=="once":
            require(v[2]==v[1]+"_once" and v[3]=="_init_"+v[1],x)
            require({b"static lean_object* "+x+b";",
                     b"static lean_once_cell_t "+x+b"_once = LEAN_ONCE_CELL_INITIALIZER;",
                     b"static lean_object* _init_"+x+b"(void){"} <= lines,x)
        else:
            arity = int(v[2]) if k=="clos" else len(v[2])
            params = decl[x]
            if k=="clos" and arity>16:
                # The runtime passes the closure callback one array for this ABI.
                require(len(params)==1 and re.fullmatch(rb"lean_object\*\*(?: \w+)?",params[0]),x)
                stats["array_callbacks"]+=1
            else:
                require(arity==len(params) and all(re.fullmatch(rb"lean_object\*(?: v_\w+)?",p)
                                                   for p in params),(x,params))
    stats["static_declarations"]+=len(pre)
    return b"".join(k+b"\n" for k in pre.values())


def extract(ir, index):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"call"))
    from cases_call import FUNCTIONS, MODULES
    for file, pin in (("Functions.tsv", FUNCTIONS), ("Modules.tsv", MODULES)):
        require(digest((index / file).read_bytes()) == pin, file)
    rows = Path(__file__).with_name("selection.tsv").read_bytes()
    require(digest(rows)==SELECTION, "pinned indexes")
    selection = {}
    for line in rows.splitlines()[1:]:
        ordinal,member = line.split(b"\t")
        selection[int(ordinal)] = b"-" if member==b"-" else f"m{int(member):06d}.o".encode()
    require(len(selection)==COUNT, "inventory")
    ordinal = 0
    data = bytearray()
    stats = Counter()
    with (index/"Functions.tsv").open("rb") as f,(index/"Modules.tsv").open(encoding="utf8",newline="") as h:
        f.readline()
        for i,r in enumerate(csv.DictReader(h,delimiter="\t")):
            mod, group = r["module"], r["group"]
            require(f.tell()==int(r["index_offset"]),mod)
            block=f.read(int(r["index_bytes"])).splitlines()
            require(len(block)==int(r["functions"]), mod)
            src = None
            for row in block:
                member = selection.get(ordinal)
                ordinal += 1
                if member is None:
                    continue
                if src is None:
                    src = (ir/(group+"-index")/(mod.replace(".", "/")+".c")).read_bytes()
                    require(digest(src)==r["c_sha256"],mod)
                    lines = set(src.splitlines())
                    decl = prototypes(lines)
                module,name,_,start,count,_ = row.split(b"\t",5)
                raw = src[int(start):int(start)+int(count)]
                require(module==mod.encode() and len(raw)==int(count),mod)
                plan = parse(raw,name)
                feed = qualify(lines,decl,plan,stats)+raw
                packed = json.dumps(plan,separators=(",",":")).encode()
                data.extend(frame(b"\0".join((module,group.encode(),name,member,raw,feed,packed))))
            if (i+1)%2000==0:
                print("Processed",i+1,mod,dict(stats),flush=True)
        require(ordinal==517741 and not f.read(),"inventory size")
    require(stats=={"exported_cast":227,"static_declarations":19071,"array_callbacks":18},stats)
    return bytes(data)


def records(data):
    require(digest(data)==CAPTURE, "capture")
    names, modules, members = set(), set(), set()
    groups = Counter()
    for i,b in enumerate(unpack(data)):
        m,g,n,k,raw,feed,plan = b.split(b"\0")
        p = json.loads(plan)
        require(n not in names and parse(raw,n)==p and feed.endswith(raw),n)
        names.add(n)
        modules.add(m)
        groups[g.decode()]+=1
        if k!=b"-":
            members.add(k)
        else:
            require(m in (b"LeanIR",b"Leanc"),m)
        yield i,m.decode(),g.decode(),n.decode(),k.decode(),raw,feed,p
    require(len(names)==COUNT and len(modules)==4578 and len(members)==4576 and groups==GROUPS,groups)


def materialize(data,out):
    rows = list(records(data))
    out.mkdir(parents=True)
    save(out/"Source.bin",data)
    with (out/"Body.tsv").open("x",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("number module group name member argc locals steps c_sha256 input_sha256".split())
        for i,m,g,n,k,raw,feed,p in rows:
            w.writerow([i,m,g,n,k,len(p["args"]),len(p["locals"]),len(p["ops"]),digest(raw),digest(feed)])
    batches = []
    for i in range(0,len(rows),512):
        block=rows[i:i+512]
        b=b"".join(frame(row[6]) for row in block)
        require(len(b)<=8388608,i)
        name=f"C{len(batches):03d}.bin"
        save(out/name,b)
        batches.append([name,len(block),len(b),digest(b)])
    text=dict(version=1,definitions=COUNT,modules=4578,groups=GROUPS,archive=35353,
              capture=CAPTURE,table=digest((out/"Body.tsv").read_bytes()),batches=batches)
    save(out/"Inputs.json",(json.dumps(text,sort_keys=True,indent=2)+"\n").encode())
    print("PASS",len(rows),text["table"],len(batches),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("ir","index","out"):
        p.add_argument(key,type=Path)
    args=p.parse_args()
    materialize(extract(args.ir,args.index),args.out)
