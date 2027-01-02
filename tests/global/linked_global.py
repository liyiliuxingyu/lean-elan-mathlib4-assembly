#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Resolve every active global accessor against the final PE or Linux PIE."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
from struct import pack_into, unpack_from
import sys
from cases_global import save, require, digest, refs, unpack
from verify_global import TOTAL, INDEX, recipe, check

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"init"))
from verify_image import image

RESULTS = "423eef3e196317a106f9fb3e86430bb565a5c5d991daaf515cec9979eb62e838"


def selected(path, elf, wanted):
    symbols = {}
    parts = {}
    label = 4 if elf else 3
    pat = re.compile(rb"\bG([0-9]{5})\.o\)?:\(\.text\)$")
    with path.open("rb") as f:
        for line in f:
            require(b"__retired_leanasm_" not in line, "retired function in linked image")
            if b".o" in line and b":(.text)" in line:
                m = pat.search(line.rstrip())
                if m:
                    i = int(m[1])
                    w = line.split(None,label)
                    require(i < TOTAL and i not in parts, ("duplicate", i))
                    parts[i] = int(w[0],16), int(w[2 if elf else 1],16)
            if b" l" not in line and b" __leanasm_cell_" not in line:
                continue
            w = line.split(None,label)
            if len(w) > label:
                k = w[label].strip()
                if k in wanted:
                    addr = int(w[0],16)
                    require(symbols.setdefault(k,addr) == addr, ("conflicting symbol",k))
    return parts, symbols


def nonexec(data, elf):
    spans = []
    if elf:
        off, = unpack_from("<Q", data, 32)
        width, n = unpack_from("<HH",data,54)
        for i in range(n):
            kind, flags, _, start, _, _, length = unpack_from("<IIQQQQQ",data,off+i*width)
            if kind == 1 and flags & 5 == 4:
                spans.append((start, start+length, flags & 2))
    else:
        pe, = unpack_from("<I", data, 60)
        n, = unpack_from("<H", data, pe+6)
        opt, = unpack_from("<H", data, pe+20)
        for i in range(n):
            off = pe+24+opt+40*i
            length, start = unpack_from("<II",data,off+8)
            flags, = unpack_from("<I", data, off+36)
            if flags & 0x60000000 == 0x40000000:
                spans.append((start, start+length, flags & 0x80000000))
    def check_data(pos, write):
        require(any(a <= pos and pos+8 <= b and (not write or w) for a,b,w in spans),
                ("unmapped data", hex(pos), write))
    return check_data


def audit(exe, layout, index, objects, out, elf=False, full=False):
    require(digest(index.read_bytes()) == INDEX, "index")
    with index.open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    require(len(rows) == TOTAL and digest((objects/"Results.json").read_bytes()) == RESULTS, "inputs")
    hashes = json.loads((objects/"Results.json").read_bytes())["hashes"]
    wanted = {s.encode() for r in rows for s in [r["name"], *refs(r["kind"],r["base"])]}
    parts, symbols = selected(layout,elf,wanted)
    data = exe.read_bytes()
    get, unwind = image(data, elf)
    check_data = nonexec(data,elf)
    if full:
        require(len(parts) == TOTAL and wanted == symbols.keys(), ("full image", len(parts), len(symbols)))
    table = ["number\taddress\tbytes\ttargets\tsha256"]
    counts = Counter()
    seen = set()
    fmt = "elf" if elf else "coff"
    for n in range(30):
        def source(ext):
            name = f"{fmt}{n:03d}."+ext
            b = (objects/name).read_bytes()
            require(digest(b) == hashes[name], name)
            return unpack(b)
        for j, (blob, listing) in enumerate(zip(source("obj"), source("asm"), strict=True)):
            i = n*512+j
            r = rows[i]
            k = r["name"].encode()
            require((k in symbols) == (i in parts), ("address coverage", i, k))
            if i not in parts:
                continue
            plan = r["name"], r["kind"], r["base"]
            check(plan, elf, blob, listing)
            body, fixups = recipe(plan, elf)
            addr, size = parts[i]
            require(size == len(body) and symbols[k] == addr and addr not in seen and addr not in unwind, i)
            seen.add(addr)
            code = bytearray(body)
            pos = []
            for off, key in fixups:
                require(code[off:off+4] == bytes(4), (i, off))
                target = symbols[key.encode()]
                if off in (26, 31):
                    get(target, 1, 1)
                else:
                    check_data(target, r["kind"] == "once")
                pack_into("<i", code, off, target-addr-off-4)
                pos.append(f"{target:x}")
            require(code == get(addr,size,1), ("instruction or target mismatch", i, hex(addr)))
            counts["functions"] += 1
            counts["bytes"] += size
            counts["relocations"] += len(pos)
            counts[r["kind"]] += 1
            table.append(f"{i}\t{addr:x}\t{size}\t{','.join(pos)}\t{digest(code)}")
    require(len(table) == len(parts)+1, "table length")
    if full:
        require((counts["functions"], counts["bytes"], counts["relocations"]) == (15011,327097,38012), counts)
    table = ("\n".join(table)+"\n").encode()
    result = dict(executable=digest(data), counts=dict(counts), table=digest(table), format=fmt)
    out.mkdir(parents=True)
    save(out/"Verified.tsv", table)
    save(out/"Results.json", (json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    print("PASS", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("exe","layout","index","objects","out"):
        p.add_argument(k, type=Path)
    p.add_argument("--elf", action="store_true")
    p.add_argument("--full", action="store_true")
    audit(**vars(p.parse_args()))
