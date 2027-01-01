#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reconstruct each call sequence and all relocations independently of the assembler."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import struct
import subprocess
from cases_apply import digest, save, parse, require, unpack

INDEX = "673be0b276dfc7faac57c2f6fffd7f4a7e8927c4cf5bd0e51682e3c7726a0b41"
TOTAL = 9663
BATCHES = (TOTAL+511)//512
COLD = "lean_dec_ref_cold"


def pack(fmt, *data):
    return struct.pack("<"+fmt, *data)


def recipe(plan, elf):
    name, argc, actions = plan
    regs = [7, 6, 2, 1, 8, 9] if elf else [1, 2, 8, 9]
    n = len(regs)
    rel = []
    body = bytearray(bytes.fromhex("48 81 ec 38 02 00 00"))

    def mem(load, reg, disp):
        mod = 0 if not disp else 1 if disp < 128 else 2
        body.extend([0x4c if reg & 8 else 0x48, 0x8b if load else 0x89,
                     mod*64 + (reg % 8)*8 + 4, 36])
        if mod:
            body.extend(pack("B" if mod == 1 else "I", disp))

    def source(i):
        if 32 <= i < 32 + written:
            return 8*i
        require(0 <= i < argc, name)
        return 8*i + (512 if i < n else 528 if elf else 576)

    def call(symbol):
        rel.append((len(body)+1, symbol))
        body.extend(b"\xe8\0\0\0\0")

    for i, reg in enumerate(regs):
        mem(False, reg, 512+i*8)

    def release(ref):
        if not ref:
            body.extend(bytes.fromhex("40 f6 c7 01 75 15" if elf else "f6 c1 01 75 15"))
        body.extend(bytes([0x8b, regs[0], 0x83, 0xf8, 1, 0x7e, 5, 0x83, 0x28+regs[0], 1]))
        body.extend(bytes.fromhex("eb 09 85 c0 74 05"))
        call(COLD)

    written = 0
    for op, *args in actions:
        if op == "apply":
            for i, j in enumerate(args):
                mem(True, regs[i] if i < n else 0, source(j))
                if i >= n:
                    mem(False, 0, (i-6 if elf else i)*8)
            call("lean_apply_"+str(len(args)-1))
        elif op == "box":
            body.extend(pack("BI", 184, 2*args[0]+1))
        else:
            mem(True, 0, source(args[0]))
            if op == "return":
                body.extend(bytes.fromhex("48 81 c4 38 02 00 00 c3"))
                continue
            if op in ("inc", "inc_ref"):
                if op == "inc":
                    body.extend(bytes.fromhex("a8 01 75 17"))
                body.extend(bytes.fromhex("8b 08 85 c9 7e 05 83 00 01 eb 0c 81 f9 00 00 00 90 76 04 f0 83 28 01"))
                continue
            if op in ("dec", "dec_ref"):
                body.extend(bytes.fromhex("48 89 c7" if elf else "48 89 c1"))
                release(op == "dec_ref")
                continue
            require(op == "get", op)
            disp = 8*(1+args[1])
            body.extend(bytes.fromhex("48 8b"))
            body.extend(pack("BB", 64, disp) if disp < 128 else pack("BI", 128, disp))
        mem(False, 0, 256+8*written)
        written += 1
    return bytes(body), rel


def coff(plan, data, refs):
    name = plan[0]
    indices = {s:i+2 for i,s in enumerate(dict.fromkeys(k for _,k in refs))}
    strings = bytearray()

    def symbol(n, section=0, local=False):
        tag = n.encode()
        if len(tag) > 8:
            strings.extend(tag+b"\0")
            tag = pack("II", 0, 3+len(strings)-len(tag))
        return pack("8sIhHBB", tag, 0, section, 0 if local else 32, 3 if local else 2, 0)

    symbols = symbol(name, 1) + symbol(".xdata", 2, True) + b"".join(symbol(k) for k in indices)
    reloc = b"".join(pack("IIH", at, indices[k], 4) for at,k in refs)
    unwind = bytes.fromhex("01 07 02 00 07 01 47 00")
    pdata = pack("III", 0, len(data), 0)
    indirect = b"".join(pack("IIH", i*4, j, 3) for i, j in enumerate([0, 0, 1]))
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
    name = plan[0]
    indices = {s:i+2 for i,s in enumerate(dict.fromkeys(k for _,k in refs))}
    strings = bytearray(b"\0")
    symbols = bytearray(24)
    for idx, k in enumerate([name, *indices]):
        symbols.extend(pack("IBBHQQ", len(strings), 18, 0, int(not idx), 0, len(data) if idx == 0 else 0))
        strings.extend(k.encode()+b"\0")
    entries = b"".join(pack("QQq", loc, 4+(indices[k]<<32), -4) for loc, k in refs)
    relpos = (1088+len(data)+7)&-8
    names = bytearray(b"\0")
    def sh(k, kind, flags, off, size, link, info, align, ent):
        pos = len(names)
        names.extend(k+b"\0")
        return pack("IIQQQQIIQQ", pos, kind, flags, 0, off, size, link, info, align, ent)
    h = pack("16sHHIQQQIHHHHHH", b"\x7fELF\x02\x01\x01", 1, 62, 1, 0, 0, 64, 0, 64, 0, 0, 64, 7, 5)
    h += bytes(64)
    h += sh(b".text", 1, 6, 1088, len(data), 0, 0, 16, 0)
    h += sh(b".rela.text", 4, 64, relpos, len(entries), 3, 1, 8, 24)
    h += sh(b".symtab", 2, 0, 512, len(symbols), 4, 1, 8, 24)
    h += sh(b".strtab", 3, 0, relpos+len(entries), len(strings), 0, 0, 1, 0)
    h += sh(b".shstrtab", 3, 0, 992, len(names)+len(b".shstrtab\0.note.GNU-stack\0"), 0, 0, 1, 0)
    h += sh(b".note.GNU-stack", 1, 0, 1088, 0, 0, 0, 1, 0)
    return (((h+symbols).ljust(992, b"\0")+names).ljust(1088, b"\0")+data).ljust(relpos, b"\0")+entries+strings


def check(plan, elf, blob, asm):
    code, refs = recipe(plan, elf)
    expected = elf64(plan, code, refs) if elf else coff(plan, code, refs)
    if expected != blob:
        k = next((i for i,(x,y) in enumerate(zip(expected,blob)) if x!=y), min(len(expected), len(blob)))
        raise ValueError((plan, elf, len(expected), len(blob), k, expected[k:k+30].hex(), blob[k:k+30].hex()))
    require(asm.count(b"\n"+plan[0].encode()+b":\n") == 1, plan)
    calls = [s[9:].decode() for s in asm.splitlines() if s.startswith(b"    call ")]
    require(calls == [k for _,k in refs], (plan, calls))
    return len(code), len(refs)


def verify(tool, inputs, out, first=0, stop=BATCHES):
    tool = tool.resolve(strict=True)
    inputs = inputs.resolve(strict=True)
    out = out.resolve()
    out.mkdir(parents=True)
    require(digest((inputs/"Apply.tsv").read_bytes()) == INDEX, "Apply.tsv")
    require(0 <= first < stop <= BATCHES, "batch range")
    stats = Counter()
    hashes = {}
    with (inputs/"Apply.tsv").open(encoding="utf-8", newline="") as f:
        rows = csv.DictReader(f, delimiter="\t")
        for i in range(first*512):
            next(rows)
        for index in range(first, stop):
            src = inputs / f"C{index:03d}.batch"
            data = src.read_bytes()
            plans = []
            for j, c in enumerate(unpack(data)):
                r = next(rows)
                plan = parse(c)
                require(plan and r["c_sha256"] == digest(c) and int(r["number"]) == j+index*512, r)
                name, argc, seq = plan
                count = Counter(a[0] for a in seq)
                arities = ",".join(str(len(a)-2) for a in seq if a[0] == "apply")
                fields = [name, argc, len(seq), arities, count["get"], count["inc"]+count["inc_ref"],
                          count["dec"]+count["dec_ref"], count["box"]]
                require(list(map(str,fields)) == [r[k] for k in
                        ("name","args","steps","arities","gets","increments","drops","boxes")], name)
                plans.append(plan)
            require(len(plans) == min(512, TOTAL-index*512), index)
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
                    stats[t+"_calls"] += n
                stats[t+"_bytes"] += len(b)-4*len(plans)
                stats[t+"_text"] += len(s)-4*len(plans)
            stats["batches"] += 1
            print("PASS", index, stats["coff_functions"], flush=True)
        if stop == BATCHES:
            require(next(rows, None) is None, "end of file")
    report = dict(first=first, stop=stop, counts=stats, hashes=hashes)
    save(out / "Results.json", (json.dumps(report, sort_keys=True, indent=2)+"\n").encode())
    print("PASS", dict(stats), digest((out/"Results.json").read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("tool", "inputs", "out"):
        p.add_argument(k, type=Path)
    p.add_argument("--first", type=int, default=0)
    p.add_argument("--stop", type=int, default=BATCHES)
    verify(**vars(p.parse_args()))
