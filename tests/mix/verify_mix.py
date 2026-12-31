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
from cases_mix import digest, save, parse, seq, require
from cases_call import unpack
from verify_call import coff, elf64

INDEX = "c7d4d6a5f87b41fb94d53ba162825efb71b8fc3586eff54709dd2eb63ac61d5a"
COLD = "lean_dec_ref_cold"


def pack(fmt, *data):
    return struct.pack("<"+fmt, *data)


def recipe(plan, elf):
    name, ins, target, abi, early, slots, drops, box = plan
    argc = len(ins)-1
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

    extend = {1:"0f b6 c0", 2:"0f b7 c0", 3:"89 c0"}
    converted = 0
    for v in early:
        op, k = divmod(v,32)
        mem(True, 0, source(k))
        if op>=5:
            body.extend(bytes.fromhex("48 89 c7" if elf else "48 89 c1"))
            release(op==6)
        else:
            body.extend(bytes.fromhex("48 8b 40 08" if op==4 else "48 d1 e8 "+extend[op]))
            mem(False, 0, 256+8*converted)
            converted += 1
    for i, j in enumerate(slots):
        require(j<32+converted, (name, j))
        mem(True, regs[i] if i < n else 0, source(j) if j<32 else j*8)
        if i >= n:
            mem(False, 0, (i-6 if elf else i)*8)
    call(target)
    if drops:
        mem(False, 0, 560)
        for idx in drops:
            mem(True, regs[0], source(idx & 31))
            release(idx & 32)
        mem(True, 0, 560)
    if box:
        body.extend(bytes.fromhex(extend[box]+" 48 8d 44 00 01"))
    body.extend(bytes.fromhex("48 81 c4 38 02 00 00 c3"))
    return bytes(body), rel


def check(plan, elf, blob, asm):
    code, refs = recipe(plan, elf)
    layout = (plan[0], None, plan[2], None, len(refs)>1)
    expected = (elf64 if elf else coff)(layout, code, refs)
    if expected != blob:
        k = next((i for i,(x,y) in enumerate(zip(expected,blob)) if x!=y), min(len(expected), len(blob)))
        raise ValueError((plan, elf, len(expected), len(blob), k, expected[k:k+30].hex(), blob[k:k+30].hex()))
    require(asm.count(b"\n"+plan[0].encode()+b":\n") == 1, plan)
    calls = [s[9:].decode() for s in asm.splitlines() if s.startswith(b"    call ")]
    require(calls == [k for _,k in refs], (plan, calls))
    return len(code), len(refs)


def verify(tool, inputs, out, first=0, stop=112):
    tool = tool.resolve(strict=True)
    inputs = inputs.resolve(strict=True)
    out = out.resolve()
    out.mkdir(parents=True)
    require(digest((inputs/"Mix.tsv").read_bytes()) == INDEX, "Mix.tsv")
    stats = Counter()
    hashes = {}
    with (inputs/"Mix.tsv").open(encoding="utf-8", newline="") as f:
        rows = csv.DictReader(f, delimiter="\t")
        for i in range(first*512):
            next(rows)
        for index in range(first, stop):
            src = inputs / f"C{index:03d}.batch"
            data = src.read_bytes()
            plans = []
            for j, c in enumerate(unpack(data)):
                r = next(rows)
                plan = parse(c.decode("ascii"))
                require(plan and r["c_sha256"] == digest(c) and int(r["number"]) == j+index*512, r)
                name, ins, target, abi, pre, slots, drops, box = plan
                require([name, ins, target, abi, seq(pre), seq(slots), seq(drops), str(box)] ==
                        [r[k] for k in ("name","signature","target","abi","early","arguments","drops","box")], name)
                plans.append(plan)
            require(len(plans) == min(512, 57250-index*512), index)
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
        if stop == 112:
            require(next(rows, None) is None, "end of file")
    report = dict(first=first, stop=stop, counts=stats, hashes=hashes)
    save(out / "Results.json", (json.dumps(report, sort_keys=True, indent=2)+"\n").encode())
    print("PASS", dict(stats), digest((out/"Results.json").read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("tool", "inputs", "out"):
        p.add_argument(k, type=Path)
    p.add_argument("--first", type=int, default=0)
    p.add_argument("--stop", type=int, default=112)
    verify(**vars(p.parse_args()))
