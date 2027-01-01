#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Recompute the code, both object layouts and every relocation independently."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
from struct import pack as _pack
import subprocess
from cases_init import START, digest, save, unpack, parse, require

INDEX = "92eecb7fd741ce647fba660b7df9b0e7b7a0a640e803db921ed2240d49eb8700"
BATCH = "daae476d338674a513353b54e9e30d7e7e4955245781ca0528ae53941963b2fb"
BEAT = "lean_inc_heartbeat"
ALLOCATE = "lean_alloc_object"
COLD = "lean_dec_ref_cold"


def pack(fmt, *values):
    return _pack("<"+fmt, *values)


def recipe(plan, elf):
    fn, kind, boot, calls = plan
    external = [BEAT, ALLOCATE] + ([START[boot]] if boot else []) + ([COLD] if calls else [])
    external += list(dict.fromkeys(calls))
    sym = {k:i+3 for i,k in enumerate(external)}
    code = bytearray.fromhex("48 83 ec 08 40 88 3c 24" if elf else "48 83 ec 28 88 4c 24 20")
    guard = len(code)
    code.extend(bytes.fromhex("48 8d 05"))
    relocations = [(len(code),1)]
    code.extend(bytes.fromhex("00 00 00 00 80 38 00 0f 85"))
    success = len(code)
    code.extend(bytes.fromhex("00 00 00 00 c6 00 01"))
    errors = []

    def invoke(name):
        code.append(232)
        relocations.append((len(code), sym[name]))
        code.extend(bytes(4))

    def patch(pos):
        code[pos:pos+4] = pack("i",len(code) - (pos+4))

    if boot:
        invoke(START[boot])
    for t in calls:
        code.extend(bytes.fromhex("0f b6 3c 24" if elf else "0f b6 4c 24 20"))
        invoke(t)
        code.extend(bytes.fromhex("80 78 07 01 0f 84"))
        errors.append(len(code))
        code.extend(bytes(4))
        code.extend(bytes.fromhex("83 38 01 7e 05 83 28 01 eb 0d 83 38 00 74 08 48 89"))
        code.append(0xc7 if elf else 0xc1)
        invoke(COLD)
    if not kind and not boot:
        code.extend(pack("Bi",233,guard - len(code) - 5))
    patch(success)
    invoke(BEAT)
    code.extend(pack("BI",191 if elf else 185,24))
    invoke(ALLOCATE)
    code.extend(bytes.fromhex("48 c7 00 10 00 00 00 48 83 c0 08 c7 00 01 00 00 00 "
                              "c7 40 04 00 00 01 00 48 c7 40 08 01 00 00 00"))
    for pos in errors:
        patch(pos)
    code.extend(bytes.fromhex("48 83 c4 08 c3" if elf else "48 83 c4 28 c3"))
    strings = bytearray(4)
    off = {}
    for k in [fn,*external]:
        off[k] = len(strings)
        strings.extend(k.encode()+b"\0")
    return code, relocations, external, off, strings


def coff(code, rel, syms, off, strings):
    end = 240+len(code)
    prefix = pack("HHIIIHH",0x8664,4,0,end+10*len(rel),3+len(syms),0,0)

    def section(name, n, at, flags, r=0, count=0):
        return pack("8sIIIIIIHHI",name,0,0,n,at,r,0,count,0,flags)

    sections = (section(b".text",len(code),240,0x60500020,end,len(rel)) +
                section(b".data",1,180,0xc0100040) + section(b".xdata",8,184,0x40300040) +
                section(b".pdata",12,192,0x40300040,204,3))
    info = bytes(4)+bytes([1,4,1,0,4,66,0,0])+pack("III",0,len(code),0)
    unwind = b"".join(pack("IIH",i*4,k,3) for i,k in enumerate([0,0,2]))+bytes(6)
    text_rel = b"".join(pack("IIH",a,k,4) for a,k in rel)
    symbols = pack("IIIHHBB",0,4,0,1,32,2,0)
    symbols += pack("8sIHHBB",b".data",0,2,0,3,0)+pack("8sIHHBB",b".xdata",0,3,0,3,0)
    symbols += b"".join(pack("IIIHHBB",0,off[k],0,0,32,2,0) for k in syms)
    return prefix+sections+info+unwind+code+text_rel+symbols+pack("I",len(strings))+strings[4:]


def elf64(code, rel, syms, off, strings):
    header = pack("16sHHIQQQIHHHHHH",b"\x7fELF\x02\x01\x01",1,62,1,0,0,64,0,64,0,0,64,8,6)
    names = b"\0.text\0.data\0.rela.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0"
    tab = bytearray(64)

    def section(n, typ, flags, at, size, link=0, info=0, align=1, entry=0):
        tab.extend(pack("IIQQQQIIQQ",names.index(b"\0"+n+b"\0")+1,typ,flags,0,at,size,link,info,align,entry))

    padding = bytes(-len(code)%8)
    ra = 672+len(code)+len(padding)
    sa = ra+24*len(rel)
    ta = sa+24*(3+len(syms))
    section(b".text",1,6,672,len(code),align=16)
    section(b".data",1,3,576,1)
    section(b".rela.text",4,64,ra,sa-ra,4,1,8,24)
    section(b".symtab",2,0,sa,ta-sa,5,2,8,24)
    section(b".strtab",3,0,ta,len(strings))
    section(b".shstrtab",3,0,577,len(names))
    section(b".note.GNU-stack",1,0,576,0)
    lines = b"".join(pack("QIIq",a,2 if k==1 else 4,k,-4) for a,k in rel)
    symbols = bytes(24)+pack("IBBHQQ",0,3,0,2,0,0)+pack("IBBHQQ",4,18,0,1,0,len(code))
    symbols += b"".join(pack("IBBHQQ",off[k],18,0,0,0,0) for k in syms)
    return (header+tab+b"\0"+names).ljust(672,b"\0")+code+padding+lines+symbols+strings


def check(plan, elf, blob, asm):
    fn, kind, boot, calls = plan
    parts = recipe(plan, elf)
    expected = (elf64 if elf else coff)(*parts)
    require(blob==expected,("object",fn,elf,len(blob),len(expected)))
    order = ([START[boot]] if boot else [])+[v for k in calls for v in [k,COLD]]+[BEAT,ALLOCATE]
    printed = [s[9:] for s in asm.decode("ascii").splitlines() if s.startswith("    call ")]
    require(order==printed and asm.count(b"    {disp32} je .Lreturn\n")==len(calls),fn)
    require(asm.count(b"    {disp32} jmp .Lguard\n")==int(not kind and not boot), fn)
    return len(parts[0]),len(parts[1])


def verify(tool, inputs, out, first=0, stop=68):
    tool = tool.resolve(strict=True)
    inputs = inputs.resolve(strict=True)
    out = out.resolve()
    out.mkdir(parents=True)
    require(digest((inputs/"Init.tsv").read_bytes())==INDEX, "index")
    raw = (inputs/"Batches.json").read_bytes()
    require(digest(raw)==BATCH and 0<=first<stop<=68, "batches")
    batches = json.loads(raw)
    stats = Counter()
    hashes = {}
    with (inputs/"Init.tsv").open(encoding="utf-8", newline="") as f:
        rows = csv.DictReader(f, delimiter="\t")
        for _ in range(batches[first]["first"]):
            next(rows)
        for index in range(first,stop):
            item = batches[index]
            src = inputs/item["file"]
            data = src.read_bytes()
            require(digest(data)==item["sha256"],src.name)
            plans = []
            for j,c in enumerate(unpack(data)):
                r = next(rows)
                plan = parse(c.decode("ascii"))
                require(plan and r["c_sha256"]==digest(c) and int(r["number"])==item["first"]+j,r)
                fn, kind, boot, calls = plan
                require(r["name"]==fn and int(r["calls"])==len(calls),fn)
                require(r["order_sha256"]==digest(("\n".join(calls)+"\n").encode()),fn)
                plans.append(plan)
            require(len(plans)==item["end"]-item["first"],index)
            hashes[src.name] = digest(data)
            for t in ("coff", "elf"):
                stem = f"{t}{index:03d}"

                def produce(option, path, ext):
                    dest = out/(stem+"."+ext)
                    p = subprocess.run([tool,"--batch-"+option,path,dest],cwd=out,
                                       stdin=subprocess.DEVNULL,capture_output=True,timeout=600)
                    require((p.returncode,p.stdout,p.stderr)==(0,b"",b""),(stem,option,p))
                    return dest

                obj = produce(t,src,"obj")
                listing = produce("recover",obj,"asm")
                back = produce("assemble",listing,"back")
                direct = produce("asm-"+t,src,"direct")
                b,s = obj.read_bytes(),listing.read_bytes()
                require(b==back.read_bytes() and s==direct.read_bytes(),stem)
                hashes[obj.name],hashes[listing.name] = digest(b),digest(s)
                for plan,blob,asm in zip(plans,unpack(b),unpack(s),strict=True):
                    size,n = check(plan,t=="elf",blob,asm)
                    stats[t+"_functions"] += 1
                    stats[t+"_machine"] += size
                    stats[t+"_relocations"] += n
                stats[t+"_bytes"] += len(b)-4*len(plans)
                stats[t+"_text"] += len(s)-4*len(plans)
            stats["batches"] += 1
            print("PASS",index,stats["coff_functions"],flush=True)
        if stop==68:
            require(next(rows,None) is None,"end of index")
    report = dict(first=first,stop=stop,counts=stats,hashes=hashes)
    save(out/"Results.json",(json.dumps(report,sort_keys=True,indent=2)+"\n").encode())
    print("PASS",dict(stats),digest((out/"Results.json").read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("tool", "inputs", "out"):
        p.add_argument(k, type=Path)
    p.add_argument("--first", type=int, default=0)
    p.add_argument("--stop", type=int, default=68)
    verify(**vars(p.parse_args()))
