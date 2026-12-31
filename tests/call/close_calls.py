#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Close wrappers over real stage 160 definitions. No substituted call target."""
import argparse
from collections import Counter
import csv
from pathlib import Path
from verify_call import INDEX, require, parse_call, check, unpack, digest, save
from verify import LEAF, inspect_object
from cases import parse
from native import archive


def select(index, build, names, kind, leaf=False, need=True):
    result = {}
    symbols = set()
    metadata = index / ("Leaf.tsv" if leaf else "Calls.tsv")
    require(digest(metadata.read_bytes()) == (LEAF if leaf else INDEX), "catalog")
    groups = {}
    with metadata.open(encoding="utf8",newline="") as f:
        for row in csv.DictReader(f,delimiter="\t"):
            name = row["symbol" if leaf else "name"]
            if (name in names if leaf else row["ends_in_leaf"] == "1"):
                i = int(row["number"])
                groups.setdefault(i//512, {})[i%512] = (i,name,row["c_sha256"])
                symbols.add(name)
    for block, entries in sorted(groups.items()):
        key = f"{block:03d}" if leaf else f"{block:04d}"
        code = list(unpack((index/("C"+key+".batch")).read_bytes()))
        if need:
            objs = list(unpack((build/(kind+key+".obj")).read_bytes()))
            asm = list(unpack((build/(kind+key+".asm")).read_bytes()))
        for j,(number,name,pin) in entries.items():
            c = code[j]
            require(digest(c) == pin, name)
            plan = parse(c) if leaf else parse_call(c)
            require(plan and plan[0]==name, (number,name))
            b, s = (objs[j],asm[j]) if need else (b"",b"")
            if need:
                if leaf:
                    inspect_object(b,plan,kind=="elf")
                else:
                    check(plan,kind=="elf",b,s)
            require(name not in result,name)
            result[name] = (number,plan,c,b,s)
    require(len(result)==len(symbols), "duplicate symbols")
    return result


def make(inputs, objects, leaves, prior, out, elf=False, sources=False):
    out.mkdir(parents=True)
    kind = "elf" if elf else "coff"
    wrappers = select(inputs, objects, None, kind, need=not sources)
    required = {row[1][2] for row in wrappers.values()} - set(wrappers)
    bottom = select(leaves, prior, required, kind, True, not sources)
    require(len(wrappers) == 16058 and len(bottom) == 15753 and set(bottom) == required, "incomplete graph")
    graph = {}
    counts = Counter()
    table = [".data",".balign 8","table:"]
    index = ["number\tname\tcalls\tleaf\tleaf_id\targument\tfields\tretains\tdropped\theap_only"]
    for public,(i,plan,c,b,s) in wrappers.items():
        args = list(range(plan[1]))
        steps = []
        name = public
        drops = {}
        while name in wrappers:
            require(name not in steps and len(steps) < 2, name)
            steps.append(name)
            _, arity, target, slots, to_drop = wrappers[name][1]
            require(arity==len(args),name)
            for a in to_drop:
                j = args[a&63]
                require(j not in drops, (public,j))
                drops[j] = int(a>=64)
            args = [args[t] for t in slots]
            name = target
        require(name in bottom,name)
        _,arity,arg,box,fields,ref = bottom[name][1]
        require(arity==len(args),name)
        src = args[arg] if arg>=0 else -1
        require(src<0 or fields or ref or src not in drops, name)
        release = sum(1<<n for n in drops)
        heap = sum(1<<n for n,v in drops.items() if v)
        tagged = 0 if box<0 else 2*box+1
        counts[str(len(steps))] += 1
        counts["cleanup"] += len(drops)
        counts["heap_only"] += sum(drops.values())
        counts["boxed" if src<0 else "field" if fields else "input"] += 1
        table.extend([f".quad {public}", f".long {src},{tagged},{ref},{len(fields)}"])
        if fields:
            table.append(".byte "+",".join(map(str,fields)))
        table.extend([f".zero {32-len(fields)}", f".quad 0x{release:x},0x{heap:x}", f".long {i},0"])
        graph[public] = len(steps)
        index.append("\t".join(map(str,[i,public,len(steps),name,bottom[name][0],src,
                            ",".join(map(str,fields)),ref,hex(release),hex(heap)])))
    counts["leaves"] = len(bottom)
    counts["functions"] = len(wrappers)
    require(counts["1"] == 15905 and counts["2"] == 153, counts)
    table.extend([f".equ entries,{len(wrappers)}", ".ifdef REAL_RUNTIME", "success:",
                  f'    .ascii "PASS {len(wrappers)} chains, {5*len(wrappers)} calls including shared counts\\n"',
                  ".else","success:",f'    .ascii "PASS {len(wrappers)} chains, {4*len(wrappers)} calls without cold path\\n"',
                  ".endif", ".equ success_size,.-success", ""])
    save(out/"Plan.inc","\n".join(table).encode())
    save(out/"Chains.tsv",("\n".join(index)+"\n").encode())
    ordered = [*bottom.values(),*(wrappers[k] for k in sorted(graph,key=graph.get))]
    save(out/"Chains.c", b"#include <lean/lean.h>\n"+b"\n".join(item[2] for item in ordered)+b"\n")
    if not sources:
        save(out/"Chains.a",archive([(plan[0],blob) for i,plan,c,blob,s in ordered]))
        save(out/"Chains.s",b"".join(item[4] for item in ordered))
    print("PASS",kind,dict(counts),flush=True)
    for p in sorted(out.iterdir()):
        print(p.name,p.stat().st_size,digest(p.read_bytes()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ["inputs","objects","leaves","prior","out"]:
        p.add_argument(k,type=Path)
    p.add_argument("--elf",action="store_true")
    p.add_argument("--sources",action="store_true")
    make(**vars(p.parse_args()))
