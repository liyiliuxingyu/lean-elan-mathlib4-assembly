#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Select module initialization functions without global constant initialization."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "call"))
from cases_call import digest, save, unpack, walk, frame, require

PREFIX = ("initialize_", "runtime_initialize_", "meta_initialize_")
FLAGS = ("_G_initialized", "_G_runtime_initialized", "_G_meta_initialized")
START = ("", "lean_initialize", "lean_initialize_runtime_module")
LIMIT = 9216
NAME = r"(?:runtime_|meta_)?initialize_\w+"
HEADER = re.compile(r"LEAN_EXPORT\s+lean_object\s*\*\s*("+NAME+r")\s*\(\s*uint8_t\s+builtin\s*\)\s*\{", re.ASCII)
WORD = re.compile(r"\w+|[()*{};=]", re.ASCII)
OK = "return lean_io_result_mk_ok ( lean_box ( 0 ) ) ;".split()
TAIL = "( builtin ) ; if ( lean_io_result_is_error ( res ) ) return res ; lean_dec_ref ( res ) ;".split()


def identity(s):
    if len(s) <= 192 and re.fullmatch(NAME, s, re.ASCII):
        return next(i for i,p in enumerate(PREFIX) if s.startswith(p))


def parse(text):
    if not 0 < len(text) <= 8388608 or not text.isascii():
        return
    header = HEADER.match(text.lstrip(" \t\n\r\f\v"))
    if not header:
        return
    name = header[1]
    kind = identity(name)
    if kind is None:
        return
    body = text.lstrip(" \t\n\r\f\v")[header.end():]
    if re.search(r"[^\w()*{};= \t\r\n\f\v]",body,re.ASCII):
        return
    terms = WORD.findall(body)
    start = ["lean_object","*","res",";","if","(",FLAGS[kind],")"] + OK + [FLAGS[kind],"=","true",";"]
    if terms[:len(start)] != start:
        return
    pos = len(start)
    boot = 0
    if pos < len(terms) and terms[pos] in START[1:] and terms[pos+1:pos+4] == ["(",")",";"]:
        boot = START.index(terms[pos])
        pos += 4
    if (kind==1 and not boot) or (kind==0 and boot==2) or (kind==2 and boot):
        return
    calls = []
    while terms[pos:pos+2] == ["res","="]:
        end = pos + 3 + len(TAIL)
        if len(calls) >= LIMIT or terms[pos+3:end] != TAIL:
            return
        target = terms[pos+2]
        if identity(target) is None or target == name:
            return
        calls.append(target)
        pos = end
    final = OK if kind or boot else ["return",name,"(","builtin",")",";"]
    if terms[pos:] != final + ["}"]:
        return
    return name, kind, boot, calls


def survey(ir, index, out):
    out.mkdir(parents=True)
    seen = Counter()
    sig = set()
    freq = Counter()
    examples = []
    for mod, group, sym, b in walk(ir,index):
        seen["all"] += 1
        if not sym.startswith((b"initialize_",b"runtime_initialize_",b"meta_initialize_")):
            continue
        seen["candidates"] += 1
        n = sym.decode("ascii")
        freq[n] += 1
        if (m := HEADER.match(b.decode("ascii","replace"))) and m[1] == n:
            sig.add(n)
        if (r := parse(b.decode("ascii","replace"))):
            require(r[0]==n,n)
            examples.append((group, mod, r,b))
    ids = {e[2][0]:i for i,e in enumerate(examples)}
    require(len(ids)==len(examples) and all(count==1 for count in freq.values()),"repeated name")
    seen["selected"] = len(ids)
    seen["modules"] = len({e[1] for e in examples})
    seen["signatures"] = len(sig)
    seen["other_initializers"] = seen["candidates"] - len(ids)
    batches = []
    records = []
    block = bytearray()
    weights = 0
    first = 0
    last = 0

    def flush():
        nonlocal first, last, block, weights
        if not block:
            return
        name = f"C{len(batches):03d}.batch"
        require(len(block)<=8388608 and 0<last-first<=512, name)
        save(out/name,bytes(block))
        batches.append(dict(file=name,sha256=digest(block),first=first,end=last))
        block = bytearray()
        weights = 0
        first = last

    for i,(g,mod,(fn,kind,boot,calls),b) in enumerate(examples):
        require(fn in sig and all(t in sig for t in calls),fn)
        seen[g] += 1
        seen[PREFIX[kind][:-1]] += 1
        seen["starter_"+(START[boot] or "none")] += 1
        seen["dependencies"] += len(calls)
        seen["duplicate_calls"] += len(calls) - len(set(calls))
        seen["self_returns"] += kind==0 and boot==0
        seen["internal_calls"] += sum(k in ids for k in calls)
        seen["max_calls"] = max(seen["max_calls"],len(calls))
        seen["max_source_bytes"] = max(seen["max_source_bytes"],len(b))
        weight = 3000 + 650*len(calls)
        if i-first == 512 or weights + weight > 7300000:
            flush()
        records.append([i,g,mod,fn,kind,START[boot] or "-",len(calls),len(set(calls)),len(b),
                        len(batches),i-first,digest(b),digest(("\n".join(calls)+"\n").encode())])
        weights += weight
        block.extend(frame(b))
        last = i+1
    flush()
    require(seen["all"]==517741 and seen["selected"]==33860, seen)
    with (out/"Init.tsv").open("x",encoding="utf8",newline="") as f:
        w = csv.writer(f, delimiter="\t",lineterminator="\n")
        w.writerow("number group module name kind starter calls distinct bytes batch item c_sha256 order_sha256".split())
        w.writerows(records)
    save(out/"Batches.json",(json.dumps(batches,sort_keys=True,indent=2)+"\n").encode())
    save(out/"Stats.json",(json.dumps(seen,sort_keys=True,indent=2)+"\n").encode())
    print("PASS",len(ids),len(batches),digest((out/"Init.tsv").read_bytes()))


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ["ir","index","out"]:
        cli.add_argument(k,type=Path)
    survey(**vars(cli.parse_args()))
