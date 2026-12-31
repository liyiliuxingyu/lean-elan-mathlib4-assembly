#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Follow actual COFF .pdata references and compare unwind operations with the prologue."""
from collections import Counter
from struct import unpack_from
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
import json
import csv
import re

REGS = "rax rcx rdx rbx rsp rbp rsi rdi r8 r9 r10 r11 r12 r13 r14 r15".split()
OPNAME = {0: "PUSH_NONVOL", 1: "ALLOC_LARGE", 2: "ALLOC_SMALL", 3: "SET_FPREG",
          4: "SAVE_NONVOL", 5: "SAVE_NONVOL_FAR", 8: "SAVE_XMM128", 9: "SAVE_XMM128_FAR"}


def require(b, msg):
    if not b:
        raise ValueError(msg)


def prologues(data, text):
    require(data[:2] == b"\x64\x86" and text.startswith(b".field64 COFF\n"), "format")
    count, _, symbols, n = unpack_from("<HIII", data, 2)
    strings = symbols+18*n
    chunks, starts, names, sizes, flags = [], {}, {}, {}, {}
    for i in range(1, count+1):
        p = 20+40*(i-1)
        raw = data[p:p+8].rstrip(b"\0")
        if raw.startswith(b"/"):
            pos = strings+int(raw[1:])
            raw = data[pos:data.index(0, pos)]
        label = raw.decode("ascii")
        size, off, ptr, _, num, _, attr = unpack_from("<IIIIHHI", data, p+16)
        starts[i], sizes[i], names[i], flags[i] = off, size, label, attr
        if label.startswith(".pdata") and off and size:
            require(num*4 == size and size % 12 == 0, "table")
            chunks.append((i, off, ptr, num))
    if not chunks:
        return
    marker, lookup = 0, {}
    while True:
        marker = text.find(b"\t.code ", marker)
        if marker < 0:
            break
        sec = int(text[marker+7:marker+15], 16)
        require(int(text[marker-8:marker], 16) == starts[sec], "code offset")
        marker = text.index(b"\n", marker)+1
        lookup[sec] = marker

    def address(at, slot, delta):
        pos, index, kind = unpack_from("<IIH", data, at+slot*10)
        require(pos == slot*4 and kind == 3 and index < n, "ADDR32NB")
        value, section = unpack_from("<Ih", data, symbols+index*18+8)
        return section, value+delta, index

    for i, base, rel, count in chunks:
        for k in range(0, count, 3):
            entry = base+4*k
            triple = unpack_from("<III", data, entry)
            links = [address(rel, k+j, item) for j, item in enumerate(triple)]
            (a, begin, _), (b, end, _), (c, info, _) = links
            require(a in lookup and flags[a] & 32 and names[c].startswith(".xdata"), links)
            source, limit, header = starts[a]+begin, starts[b]+end, starts[c]+info
            v, span, slots, frame = data[header:header+4]
            require(v in (1, 9, 25) and info+4+slots*2 <= sizes[c], header)
            rows, code, operations, notes = [], {}, [], {}
            where = lookup[a]
            if begin:
                where = text.find(b"%08x\t" % source, where)
            line = source
            if span and where >= 0:
                while line < source+span:
                    stop = text.index(b"\n", where)
                    hit, _, note = text[where:stop].partition(b"\t#")
                    if note:
                        notes[len(rows)] = note.strip().decode("ascii")
                    loc = int(hit[:8], 16)
                    nxt = int(text[stop+1:stop+9], 16)
                    if loc != line or nxt <= line:
                        break
                    code[nxt-source] = len(rows)
                    rows.append([loc, data[loc:nxt].hex(), hit[9:].decode("ascii").replace("\t"," ")])
                    line, where = nxt, stop+1
            cursor, bound = header+4, header+4+slots*2
            while cursor < bound:
                loc, byte = data[cursor:cursor+2]
                op, arg = byte & 15, byte >> 4
                after = 2 if op in (4, 8) or (op, arg) == (1, 0) else (
                    4 if op in (5, 9) or op == 1 else 0)
                next_pos = cursor+after+2
                require(next_pos <= bound, "operand")
                extra = int.from_bytes(data[cursor+2:next_pos], "little")
                detail = dict(position=cursor, relative=loc, op=OPNAME[op], arg=arg,
                              extra=extra, line=code.get(loc, -1), raw=data[cursor:next_pos].hex())
                detail["delta"] = 8 if op == 0 else extra*(8 if arg == 0 else 1) if op == 1 else (
                    8*(arg+1) if op == 2 else 0)
                operations.append(detail)
                cursor = next_pos
            yield dict(section=i, table=entry, links=links, triple=triple,
                       name=names[a], start=source, end=limit, unwind=header, prolog=span,
                       notes=notes, frame=frame, raw=data[header:header+4].hex(), rows=rows, ops=operations,
                       same_section=a == b, within=end <= sizes[b] and begin < sizes[a],
                       boundary=line == source+span)


VECTOR = re.compile(r"(?:\{disp8\} )?v?mov(?:aps|apd|dqa|dqu) xmmword ptr \[(\w+)(?: ([+-]) (\d+))?\], xmm(\d+)$")
ADDRESS = re.compile(r"lea rsp, \[rax - (\d+)\]$")


def classify(f, op):
    """Direct matches are deliberately kept separate from inferred stack effects."""
    j, code, info, delta = op["line"], op["op"], op["arg"], op["delta"]
    if j < 0:
        return "zero_offset" if op["relative"] == 0 else "mismatch"
    rows = f["rows"]
    ins = rows[j][2]
    frame, shift = REGS[f["frame"] & 15], (f["frame"] >> 4)*16
    if code == "PUSH_NONVOL":
        if ins == "push "+REGS[info]:
            return "direct"
    elif code.startswith("ALLOC_"):
        if ins in (f"sub rsp, {delta}", f"add rsp, -{delta}"):
            return "direct"
        if ins == "push rax" and delta == 8:
            return "push_allocation"
        if j >= 2 and ins == "sub rsp, rax" and rows[j-1][2] == "call 0":
            # A compiler can materialize the size before saving registers.
            k = j-2
            while k >= 0 and rows[k][2].startswith("push "):
                k -= 1
            note = f["notes"].get(j-1, "").split()
            if (k >= 0 and rows[k][2] == f"mov eax, {delta}" and
                    len(note) == 4 and note[2] == "REL32" and
                    note[3] in ("___chkstk_ms", "__chkstk", "__chkstk_ms")):
                return "probe_sequence"
        if ADDRESS.fullmatch(ins):
            return "incoming_base"
    elif code == "SET_FPREG":
        address = "[rsp]" if shift == 0 else f"[rsp + {shift}]"
        if ins == f"lea {frame}, {address}" or (not shift and ins == f"mov {frame}, rsp"):
            return "direct"
    elif code == "SAVE_XMM128":
        m = VECTOR.fullmatch(ins)
        if m and int(m[4]) == info:
            base, pos = m[1], int(m[3] or "0")*(-1 if m[2] == "-" else 1)
            if base == "rsp" and pos == op["extra"]*16:
                return "direct"
            if base == frame and pos+shift == op["extra"]*16:
                return "frame_relative"
            if base == "rax" and j:
                origin = ADDRESS.fullmatch(rows[0][2])
                if origin and pos+int(origin[1]) == op["extra"]*16:
                    return "register_relative"
            if base != "rsp":
                return "other_base"
    return "mismatch"


def assess(data, text, emit=None):
    stats = Counter(objects=1)
    seen = set()
    for f in prologues(data, text):
        stats["ranges"] += 1
        require(f["same_section"] and f["within"] and f["boundary"], f["table"])
        require(f["start"] < f["end"] and f["start"]+f["prolog"] <= f["end"], f["start"])
        if f["unwind"] in seen:
            stats["shared"] += 1
        seen.add(f["unwind"])
        for op in f["ops"]:
            key = classify(f, op)
            op["check"] = key
            stats[key] += 1
            stats["operations"] += 1
        if emit:
            emit(f)
    stats["unique_headers"] = len(seen)
    if seen:
        stats["objects_with_unwind"] = 1
    return stats


def series(package, objects):
    with (package/"Catalog.tsv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            name = row["path"]
            require(row["target"] == "Windows" and
                    re.fullmatch(r"[A-Za-z]+/[0-9A-Za-z_]+\.s", name), "COFF path")
            text = (package/name).read_bytes()
            data = (objects/(name[:-2]+".o")).read_bytes()
            for raw, k in [(data, "object_sha256"), (text, "text_sha256")]:
                require(sha256(raw).hexdigest() == row[k], name)
            yield row["key"], data, text


def check_all(items, output):
    output.mkdir()
    keys = "ranges unique_headers shared operations direct push_allocation probe_sequence frame_relative register_relative zero_offset incoming_base other_base mismatch".split()
    result = Counter()
    with (output/"Frames.tsv").open("x", encoding="utf-8", newline="\n") as out:
        out.write("key\t"+"\t".join(keys)+"\n")
        for name, data, text in items:
            counters = assess(data, text)
            result.update(counters)
            out.write(name+"\t"+"\t".join(str(counters[k]) for k in keys)+"\n")
    with (output/"Summary.json").open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2, sort_keys=True)
        f.write("\n")
    print(json.dumps(result, sort_keys=True))
    require(result["ranges"] and not result["mismatch"], "see Frames.tsv")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path, help=".field64 COFF listing or trusted package directory")
    p.add_argument("object", type=Path, help="matching .o or restored Windows object tree")
    p.add_argument("--out", type=Path, help="new report directory, for directory mode only")
    a = p.parse_args()
    if a.out:
        check_all(series(a.source, a.object), a.out)
    else:
        values = []
        stats = assess(a.object.read_bytes(), a.source.read_bytes(), values.append)
        print(json.dumps(dict(summary=stats, ranges=values), indent=2))
        require(not stats["mismatch"], "unmatched operations")
