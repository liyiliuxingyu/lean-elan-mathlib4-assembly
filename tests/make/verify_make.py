#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Validate exact object bytes and all field stores independently of the compiler."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import struct
import subprocess
from cases_make import digest, frame, unpack, save, parse_make, require

INDEX = "a5b82bf5601767e1efaedc7dd76d9debbb93999e5da01ce42b9f1ef146beb718"
ALLOC = "lean_alloc_object"
BEAT = "lean_inc_heartbeat"


def pack(fmt, *data):
    return struct.pack("<"+fmt, *data)


def recipe(plan, elf):
    name, argc, target, tag, values, keep = plan
    regs = [7,6,2,1,8,9] if elf else [1,2,8,9]
    body = bytearray.fromhex("48 81 ec 38 02 00 00")
    links = []

    def load(i):
        require(0<=i<argc, plan)
        off=8*i+(512 if i<len(regs) else 528 if elf else 576)
        body.extend(bytes.fromhex("4c 8b 94 24")+pack("I",off))

    for i,reg in enumerate(regs):
        body.extend(bytes([76 if reg>=8 else 72,137,132+8*(reg%8),36])+pack("I",512+i*8))
    for k in keep:
        load(k%64)
        if k<64:
            body.extend(bytes.fromhex("41 f6 c2 01 75 1a"))
        body.extend(bytes.fromhex("41 8b 12 85 d2 7e 06 41 83 02 01 eb 0d 81 fa 00 00 00 90 76 05 f0 41 83 2a 01"))
    base=24 if target else 8
    payload=base+len(values)*8
    if not target:
        links.append((len(body)+1,BEAT))
        body.extend(bytes.fromhex("e8 00 00 00 00"))
    body.extend(pack("BI",191 if elf else 185,payload+(0 if target else 8)))
    links.append((len(body)+1,ALLOC))
    body.extend(bytes.fromhex("e8 00 00 00 00"))
    if not target:
        body.extend(bytes.fromhex("48 c7 00")+pack("I",payload)+bytes.fromhex("48 83 c0 08"))
    body.extend(bytes.fromhex("c7 00 01 00 00 00 c7 40 04"))
    body.extend(pack("HBB",0,0 if target else len(values),245 if target else tag))
    if target:
        links.append((len(body)+3,target))
        body.extend(bytes.fromhex("4c 8d 15 00 00 00 00 4c 89 50 08 c7 40 10"))
        body.extend(pack("HH",tag,len(values)))
    for i,x in enumerate(values):
        if x>=0:
            load(x)
        else:
            body.extend(b"\x41\xba"+pack("I",-2*x-1))
        off=base+i*8
        body.extend(b"\x4c\x89"+(pack("BB",80,off) if off<128 else pack("BI",144,off)))
    body.extend(bytes.fromhex("48 81 c4 38 02 00 00 c3"))
    return bytes(body),links


def coff(plan, data, refs):
    name, _, target, _, _, _ = plan
    strings = bytearray()

    def symbol(n, section=0, local=False):
        tag = n.encode()
        if len(tag) > 8:
            strings.extend(tag+b"\0")
            tag = pack("II", 0, 3+len(strings)-len(tag))
        return pack("8sIhHBB", tag, 0, section, 0 if local else 32, 3 if local else 2, 0)

    symbols = symbol(name, 1) + symbol(refs[0][1]) + symbol(".xdata", 2, True) + symbol(refs[1][1])
    reloc = b"".join(pack("IIH", at, 3 if k == refs[1][1] else 1, 4) for at, k in refs)
    unwind = bytes.fromhex("01 07 02 00 07 01 47 00")
    pdata = pack("III", 0, len(data), 0)
    indirect = b"".join(pack("IIH", i*4, j, 3) for i, j in enumerate([0, 0, 2]))
    base = 140
    r = base+len(data)+len(unwind)+len(pdata)
    head = pack("HHIIIHH", 0x8664, 3, 0, r+len(reloc)+len(indirect), len(symbols)//18, 0, 0)
    def section(k, size, at, relpos, nr, flags):
        return pack("8sIIIIIIHHI", k, 0, 0, size, at, relpos, 0, nr, 0, flags)
    head += section(b".text", len(data), base, r, len(refs), 0x60500020)
    head += section(b".xdata", 8, base+len(data), 0, 0, 0x40300040)
    head += section(b".pdata", 12, r-12, r+len(reloc), 3, 0x40300040)
    return head+data+unwind+pdata+reloc+indirect+symbols+pack("I", 4+len(strings))+strings


def elf64(plan, data, refs):
    name, _, target, _, _, _ = plan
    strings = bytearray(b"\0")
    symbols = bytearray(24)
    for idx, k in enumerate([name, refs[0][1], refs[1][1]]):
        symbols.extend(pack("IBBHQQ", len(strings), 18, 0, int(not idx), 0, len(data) if idx == 0 else 0))
        strings.extend(k.encode()+b"\0")
    entries = b"".join(pack("QQq", loc, (2 if k == target else 4)+((3 if k == refs[1][1] else 2)<<32), -4) for loc, k in refs)
    relpos = (704+len(data)+7)&-8
    names = bytearray(b"\0")
    def sh(k, kind, flags, off, size, link, info, align, ent):
        pos = len(names)
        names.extend(k+b"\0")
        return pack("IIQQQQIIQQ", pos, kind, flags, 0, off, size, link, info, align, ent)
    h = pack("16sHHIQQQIHHHHHH", b"\x7fELF\x02\x01\x01", 1, 62, 1, 0, 0, 64, 0, 64, 0, 0, 64, 7, 5)
    h += bytes(64)
    h += sh(b".text", 1, 6, 704, len(data), 0, 0, 16, 0)
    h += sh(b".rela.text", 4, 64, relpos, len(entries), 3, 1, 8, 24)
    h += sh(b".symtab", 2, 0, 512, len(symbols), 4, 1, 8, 24)
    h += sh(b".strtab", 3, 0, relpos+len(entries), len(strings), 0, 0, 1, 0)
    h += sh(b".shstrtab", 3, 0, 608, len(names)+len(b".shstrtab\0.note.GNU-stack\0"), 0, 0, 1, 0)
    h += sh(b".note.GNU-stack", 1, 0, 704, 0, 0, 0, 1, 0)
    return (((h+symbols).ljust(608, b"\0")+names).ljust(704, b"\0")+data).ljust(relpos, b"\0")+entries+strings


def check(plan, elf, blob, asm):
    code, refs = recipe(plan, elf)
    expected = elf64(plan, code, refs) if elf else coff(plan, code, refs)
    if expected != blob:
        k = next((i for i,(x,y) in enumerate(zip(expected,blob)) if x!=y), min(len(expected), len(blob)))
        raise ValueError((plan, elf, len(expected), len(blob), k, expected[k:k+30].hex(), blob[k:k+30].hex()))
    require(asm.count(b"\n"+plan[0].encode()+b":\n") == 1, plan)
    lines = asm.decode("ascii").splitlines()
    require([s.strip() for s in lines if s.startswith("    call ")] == (["call "+ALLOC] if plan[2] else ["call "+BEAT,"call "+ALLOC]),plan)
    lea = [s.strip() for s in lines if s.startswith("    lea ")]
    require(lea==(["lea r10, [rip+"+plan[2]+"]"] if plan[2] else []),plan)
    stores = [s.strip() for s in lines if s.startswith("    mov QWORD PTR [rax+")]
    offsets=([8] if plan[2] else [])+[(24 if plan[2] else 8)+8*i for i in range(len(plan[4]))]
    require(stores==[f"mov QWORD PTR [rax+{i}], r10" for i in offsets],(plan,stores))
    return len(code), len(refs)


def verify(tool, inputs, out, first=0, stop=22):
    tool = tool.resolve(strict=True)
    inputs = inputs.resolve(strict=True)
    out = out.resolve()
    out.mkdir(parents=True)
    require(digest((inputs/"Make.tsv").read_bytes()) == INDEX, "Make.tsv")
    stats = Counter()
    hashes = {}
    with (inputs/"Make.tsv").open(encoding="utf-8", newline="") as f:
        rows = csv.DictReader(f, delimiter="\t")
        for i in range(first*512):
            next(rows)
        for index in range(first, stop):
            src = inputs / f"C{index:03d}.batch"
            data = src.read_bytes()
            plans = []
            for j, c in enumerate(unpack(data)):
                r = next(rows)
                plan = parse_make(c)
                require(plan and r["c_sha256"] == digest(c) and int(r["number"]) == j+index*512, r)
                name, argc, target, tag, slots, keep = plan
                require([name, str(argc), target, str(tag), ",".join(map(str, slots)), ",".join(map(str, keep))] ==
                        [r[k] for k in ("name","arity","target","tag_or_arity","fields","retains")], name)
                plans.append(plan)
            require(len(plans) == min(512, 10758-index*512), index)
            hashes[src.name] = digest(data)
            for t in ("coff", "elf"):
                stem = f"{t}{index:03d}"
                def produce(option, path, ext):
                    dest = out/(stem+"."+ext)
                    q = subprocess.run([tool, "--batch-"+option, path, dest], cwd=out, stdin=subprocess.DEVNULL,
                                       capture_output=True, timeout=300)
                    require((q.returncode, q.stdout, q.stderr)==(0, b"", b""), (stem, option, q))
                    return dest
                obj = produce(t, src, "obj")
                listing = produce("recover", obj, "asm")
                back = produce("assemble", listing, "back")
                direct = produce("asm-"+t, src, "direct")
                b, s = obj.read_bytes(), listing.read_bytes()
                require(b == back.read_bytes() and s == direct.read_bytes(), stem)
                hashes[obj.name], hashes[listing.name] = digest(b), digest(s)
                for plan, blob, asm in zip(plans, unpack(b), unpack(s), strict=True):
                    size, n = check(plan, t == "elf", blob, asm)
                    stats[t+"_functions"] += 1
                    stats[t+"_machine"] += size
                    stats[t+"_relocations"] += n
                stats[t+"_bytes"] += len(b)-4*len(plans)
                stats[t+"_text"] += len(s)-4*len(plans)
            stats["batches"] += 1
            print("PASS", index, stats["coff_functions"], flush=True)
        if stop == 22:
            require(next(rows, None) is None, "end of file")
    report = dict(first=first, stop=stop, counts=stats, hashes=hashes)
    save(out / "Results.json", (json.dumps(report, sort_keys=True, indent=2)+"\n").encode())
    print("PASS", dict(stats), digest((out/"Results.json").read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("tool", "inputs", "out"):
        p.add_argument(k, type=Path)
    p.add_argument("--first", type=int, default=0)
    p.add_argument("--stop", type=int, default=22)
    verify(**vars(p.parse_args()))
