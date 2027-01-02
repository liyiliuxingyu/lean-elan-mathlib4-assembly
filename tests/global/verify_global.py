#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check all output bytes, text, section layout, fixups and round trips on either host."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import struct
import subprocess
from cases_global import digest, refs as names, require, save, unpack

INDEX = "874e987208e2ebdc9dcfec73901f153963ca7492b73b0553a50ba3245fb36deb"
TOTAL = 15011
BATCHES = (TOTAL+511)//512


def pack(fmt, *data):
    return struct.pack("<"+fmt, *data)


def recipe(plan, elf):
    _, kind, base = plan
    targets = names(kind, base)
    if kind == "once":
        a, b, c, d = (b"\x48\x8d\x3d", b"\x48\x8d\x35", b"\x3e", b"\x07") if elf else (
            b"\x48\x8d\x0d", b"\x48\x8d\x15", b"\x3a", b"\x01")
        last = b"\x48\x8d\x15" if elf else b"\x4c\x8d\x05"
        body = a+bytes(4)+b+bytes(4)+b"\x83"+c+b"\x01\x75\x04\x48\x8b"+d+b"\xc3"
        body += last+bytes(4)+b"\xe9"+bytes(4)
        return body, list(zip((3, 10, 26, 31), targets, strict=True))
    return b"\x48"+(b"\x8b" if kind == "load" else b"\x8d")+b"\x05"+bytes(4)+b"\xc3", [(3, targets[0])]


def listing(plan, elf):
    fn, kind, base = plan
    targets = names(kind, base)
    lines = ["# ELF" if elf else "# COFF", ".intel_syntax noprefix", ".text", ".globl "+fn,
             f".type {fn},@function" if elf else f".def {fn}; .scl 2; .type 32; .endef", fn+":"]
    if kind == "once":
        a, b, c = ("rdi", "rsi", "rdx") if elf else ("rcx", "rdx", "r8")
        lines += [f"    lea {a}, [rip+{targets[0]}]", f"    lea {b}, [rip+{targets[1]}]",
                  f"    cmp DWORD PTR [{b}], 1", "    jne 1f", f"    mov rax, QWORD PTR [{a}]", "    ret",
                  "1:", f"    lea {c}, [rip+{targets[2]}]", "    jmp "+targets[3]]
    else:
        op = "mov rax, QWORD PTR" if kind == "load" else "lea rax,"
        lines += [f"    {op} [rip+{targets[0]}]", "    ret"]
    if elf:
        lines += [f".size {fn},.-{fn}", '.section .note.GNU-stack,"",@progbits']
    return ("\n".join(lines)+"\n").encode()


def coff(plan, data, refs):
    strings, symbols = bytearray(), bytearray()
    for i, key in enumerate([plan[0]]+[name for _, name in refs]):
        tag = key.encode()
        if len(tag) > 8:
            offset = 4+len(strings)
            strings.extend(tag+b"\0")
            tag = pack("II", 0, offset)
        symbols.extend(pack("8sIhHBB", tag, 0, int(i == 0), 0 if i in (1,2) else 32, 2, 0))
    entries = b"".join(pack("IIH", at, i+1, 4) for i, (at, _) in enumerate(refs))
    r = 60+len(data)
    h = pack("HHIIIHH", 0x8664, 1, 0, r+len(entries), len(symbols)//18, 0, 0)
    h += pack("8sIIIIIIHHI", b".text", 0, 0, len(data), 60, r, 0, len(refs), 0, 0x60500020)
    return h+data+entries+symbols+pack("I", 4+len(strings))+strings


def elf64(plan, data, refs):
    name = plan[0]
    indices = {s:i+2 for i,s in enumerate(dict.fromkeys(k for _,k in refs))}
    strings = bytearray(b"\0")
    symbols = bytearray(24)
    for idx, k in enumerate([name, *indices]):
        symbols.extend(pack("IBBHQQ", len(strings), 17 if idx in (1,2) else 18, 0, int(not idx), 0, len(data) if idx == 0 else 0))
        strings.extend(k.encode()+b"\0")
    entries = b"".join(pack("QQq", loc, (4 if k == "lean_obj_once_cold" else 2)+(indices[k]<<32), -4) for loc, k in refs)
    relpos = (720+len(data)+7)&-8
    names = bytearray(b"\0")
    def sh(k, kind, flags, off, size, link, info, align, ent):
        pos = len(names)
        names.extend(k+b"\0")
        return pack("IIQQQQIIQQ", pos, kind, flags, 0, off, size, link, info, align, ent)
    h = pack("16sHHIQQQIHHHHHH", b"\x7fELF\x02\x01\x01", 1, 62, 1, 0, 0, 64, 0, 64, 0, 0, 64, 7, 5)
    h += bytes(64)
    h += sh(b".text", 1, 6, 720, len(data), 0, 0, 16, 0)
    h += sh(b".rela.text", 4, 64, relpos, len(entries), 3, 1, 8, 24)
    h += sh(b".symtab", 2, 0, 512, len(symbols), 4, 1, 8, 24)
    h += sh(b".strtab", 3, 0, relpos+len(entries), len(strings), 0, 0, 1, 0)
    h += sh(b".shstrtab", 3, 0, 656, len(names)+len(b".shstrtab\0.note.GNU-stack\0"), 0, 0, 1, 0)
    h += sh(b".note.GNU-stack", 1, 0, 720, 0, 0, 0, 1, 0)
    return (((h+symbols).ljust(656, b"\0")+names).ljust(720, b"\0")+data).ljust(relpos, b"\0")+entries+strings


def check(plan, elf, blob, asm):
    body, refs = recipe(plan, elf)
    expected = (elf64 if elf else coff)(plan, body, refs)
    require(expected == blob, ("object", plan, len(expected), len(blob)))
    require(asm == listing(plan, elf), ("assembly", plan))
    return len(body), len(refs)


def verify(tool, inputs, out, first=0, stop=BATCHES):
    tool = tool.resolve(strict=True)
    inputs = inputs.resolve(strict=True)
    out = out.resolve()
    out.mkdir(parents=True)
    require(digest((inputs/"Global.tsv").read_bytes()) == INDEX, "Global.tsv")
    require(0 <= first < stop <= BATCHES, "batch range")
    stats = Counter()
    hashes = {}
    with (inputs/"Global.tsv").open(encoding="utf-8", newline="") as f:
        rows = csv.DictReader(f, delimiter="\t")
        for i in range(first*512):
            next(rows)
        for index in range(first, stop):
            src = inputs / f"C{index:03d}.bin"
            data = src.read_bytes()
            plans = []
            for j, c in enumerate(unpack(data)):
                r = next(rows)
                require(r["input_sha256"] == digest(c) and int(r["number"]) == j+index*512, r)
                plans.append((r["name"], r["kind"], r["base"]))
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
                    stats[t+"_relocations"] += n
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
