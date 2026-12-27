#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Derive the fixed x64 Elan section and symbol layout from the GNU reference.

Development only. The release builder needs no GNU tools, map or original EXE.
The runtime linker reads the archive members themselves for code and fixups.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
from struct import pack, pack_into, unpack_from

from elan_startup import catalog, expected
from lean_layout import (HEADER, IMAGE_BASE, cstring, members, same_bytes,
                         sections, symbol, symbols, uint)
from rebuild_sdk import digest, require

HERE = Path(__file__).resolve().parent
PROFILE = HERE / "elan-layout.json"
LAYOUT = "elan.layout"
PE = 128
NAMES = (".text", ".data", ".rdata", ".pdata", ".xdata", ".bss", ".idata", ".rsrc",
         ".reloc", ".debug_info", ".debug_abbrev", ".debug_line", ".debug_str", ".debug_ranges")
NOP = tuple(bytes.fromhex(s) for s in (
    "", "90", "6690", "0f1f00", "0f1f4000", "0f1f440000", "660f1f440000", "0f1f8000000000",
    "0f1f840000000000", "660f1f840000000000", "662e0f1f840000000000"))


def records(data, table):
    start, count, strings = table
    j = 0
    while j < count:
        at = start + 18*j
        row = symbol(data, at, strings)
        yield j, row, data[at+18:at+18*(1+row[-1])]
        j += 1 + row[-1]
    require(j == count, "invalid COFF auxiliary count")


class Image:
    def __init__(self, data):
        require(digest(data) == catalog()["executable"], "unexpected reference program")
        self.data = data
        require(uint(data, 60) == PE and uint(data, PE) == 0x4550 and
                uint(data, PE+4) == 0xe8664 and unpack_from("<Q", data, PE+48)[0] == IMAGE_BASE,
                "wrong PE header")
        self.coff, self.count = unpack_from("<II", data, PE+12)
        self.strings = self.coff + 18*self.count
        require(self.strings + uint(data, self.strings) == len(data), "unexpected overlay")
        self.entries = list(records(data, (self.coff, self.count, self.strings)))
        self.globals = {(row[0], row[1], row[2]) for _, row, _ in self.entries if row[4] == 2}
        self.segments = {}
        for i, key in enumerate(NAMES):
            name, size, rva, space, ptr = unpack_from("<8s4I", data, PE + 264 + 40*i)
            name = name.rstrip(b"\0")
            if name.startswith(b"/"):
                name = cstring(data, self.strings + int(name[1:]))
            require(name == key.encode() and size > 0 and
                    ((not space and not ptr and key == ".bss") or
                     (size <= space and ptr >= HEADER and ptr + space <= self.coff and
                      not any(data[ptr+size:ptr+space]))), "unexpected PE section")
            self.segments[key] = (rva, size, ptr)

    def bases(self):
        _, size, pos = self.segments[".reloc"]
        end = pos + size
        sites = []
        while pos < end:
            page, length = unpack_from("<II", self.data, pos)
            require(page % 4096 == 0 and 8 < length <= end-pos and length % 4 == 0,
                    "bad PE relocation page")
            for off in range(pos+8, pos+length, 2):
                n = unpack_from("<H", self.data, off)[0]
                if n:
                    require(n >> 12 == 10, "expected DIR64")
                    sites.append(page + (n & 4095))
            pos += length
        require(pos == end and sites == sorted(set(sites)), "PE relocation order")
        return sites


def paths():
    return sorted(k for k in expected(catalog()) if k != "ld.rsp")


def inputs(root):
    # Index by (file number, raw member offset). Multiple members really are
    # called module.o in the same archive. Do not key by basename alone.
    data, index = [], defaultdict(list)
    for key, h in sorted(expected(catalog()).items()):
        blob = (root / key).read_bytes()
        require(digest(blob) == h, "changed link input " + key)
        if key == "ld.rsp":
            continue
        i = len(data)
        data.append(blob)
        for name, pos in members(key, blob):
            label = key if not pos else f"{key}({name.decode('ascii')})"
            for j, section, length, raw, rel, count in sections(blob, pos):
                index[label, section.decode("ascii"), length].append((i, pos, j, raw, rel, count))
            # Empty import sections define the starting lookup and IAT
            # addresses used by the descriptor in .idata$2.
            for j in range(unpack_from("<H", blob, pos+2)[0]):
                row = pos + 20 + 40*j
                section = blob[row:row+8]
                if section in (b".idata$4", b".idata$5") and not uint(blob, row+16):
                    require((uint(blob, row+32) & 65535) == 0, "empty section with fixups")
                    index[label, section.decode(), 0].append((i, pos, j+1, 0, 0, 0))
    require(len(data) == 177, "input count")
    return data, index


def map_rows(path):
    # Long section names wrap to a new line in the GNU ld map.
    segment, name = "", ""
    for line in path.read_bytes().decode("utf-8", "replace").splitlines():
        if line.startswith("."):
            segment, name = line.split()[0], ""
        if segment not in NAMES:
            continue
        if line.startswith(" ."):
            name = line.split()[0]
        if name:
            row = re.fullmatch(r"\s+(?:\.\S+\s+)?0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(.+?) *", line)
            if row:
                rva, size, key = int(row[1], 16)-IMAGE_BASE, int(row[2], 16), row[3]
                if key == "dll stuff":
                    require(name == segment == ".reloc", "extra synthetic section")
                elif size or name in (".idata$4", ".idata$5"):
                    yield segment, rva, size, key, name
                name = ""


def anchored(image, data, choice, rva):
    # Distinguish equal-size compiler-builtins stubs even when their only
    # byte differences are covered by relocations.
    i, pos, j, *_ = choice
    base = rva - image.segments[".text"][0]
    return any((row[0], base+row[1], 1) in image.globals
               for _, row, _ in records(data[i], symbols(data[i], pos))
               if row[2] == j and row[4] == 2)


def place(image, path, data, index, stats):
    selected, order, rooms = {}, {}, defaultdict(list)
    for seg, rva, length, label, name in map_rows(path):
        base, size, ptr = image.segments[seg]
        require(base <= rva < base+size and rva+length <= base+size, "map range")
        opts = [v for v in index[label, name, length] if v[:3] not in selected]
        if len(opts) > 1 and seg == ".text":
            opts = [v for v in opts if anchored(image, data, v, rva)]
        if len(opts) > 1 and all(v[:2] in order for v in opts):
            # The remaining identical compiler-builtins names use object
            # selection order, including the .pdata and .xdata contributions.
            opts = [min(opts, key=lambda v: order[v[:2]])]
        require(len(opts) == 1, f"ambiguous or missing section {label} {name}")
        i, pos, j, raw, rel, count = opts[0]
        order.setdefault((i, pos), len(order))
        selected[i, pos, j] = (rva, seg)
        if not length:
            stats["importMarkers"] += 1
            continue
        rooms[seg].append((rva, rva+length))
        stats["sections"] += 1
        if seg == ".text":
            stats["codeBytes"] += length
        if seg != ".pdata" and ptr:
            require(raw and same_bytes(data[i], pos+raw, image.data, ptr+rva-base, length,
                                       pos+rel, count), "different section bytes outside fixups")
        nsym = uint(data[i], pos+12)
        for off in range(pos+rel, pos+rel+10*count, 10):
            x, idx, kind = unpack_from("<IIH", data[i], off)
            require(kind in (1, 3, 4, 11) and idx < nsym and
                    x + (8 if kind == 1 else 4) <= length, "bad COFF relocation")
            stats["relocations"] += 1
            stats["type" + str(kind)] += 1
    return selected, order, rooms


def gaps(image, rooms):
    padding, sentinels = [], []
    for seg, (base, size, ptr) in image.segments.items():
        if seg == ".reloc":
            continue
        require(rooms[seg], "empty output section")
        cur = base
        for low, high in rooms[seg] + [(base+size, 0)]:
            require(low >= cur, "overlapping sections")
            if low > cur and ptr:
                gap = image.data[ptr+cur-base:ptr+low-base]
                if seg == ".text":
                    n = len(gap)
                    require(n <= 64 and gap == NOP[10]*(n//10) + NOP[n%10],
                            "unexpected code outside contributions")
                    padding.append((cur, n))
                elif any(gap):
                    require(seg == ".rdata" and gap in (b"\xff"*8, bytes(8)+b"\xff"*8),
                            "unexpected nonzero data gap")
                    sentinels.append(low-8)
            cur = high
    require(len(sentinels) == 2 and len(padding) == 201, "CRT or alignment profile")
    return padding, sentinels


def directory(out, image, data, selected, order):
    rows = defaultdict(list)
    for (i, pos), number in order.items():
        buf = data[i]
        count = unpack_from("<H", buf, pos+2)[0]
        out.extend(pack("<III", i, pos, count))
        for j in range(1, count+1):
            out.extend(pack("<I", selected.get((i, pos, j), (0,))[0]))
        for k, (name, value, sec, typ, cl, aux), extra in records(buf, symbols(buf, pos)):
            if (i, pos, sec) in selected:
                rva, seg = selected[i, pos, sec]
                index = NAMES.index(seg)+1
                value += rva - image.segments[seg][0]
                rows[name, value, index, typ, cl, aux].append((number, k, extra))
    return rows


def symbol_plan(out, image, rows, stats):
    data = image.data
    strings = bytearray(uint(data, image.strings))
    pack_into("<I", strings, 0, len(strings))
    # COFF section names longer than eight bytes start the GNU string table.
    names = b"".join(s.encode()+b"\0" for s in NAMES[9:])
    strings[4:4+len(names)] = names
    for j, row, aux in image.entries:
        name, value, sec, typ, cl, n = row
        at = image.coff + 18*j
        ptr = uint(data, at+4) if uint(data, at) == 0 else 0
        require(bool(ptr) == (len(name) > 8) and name and b"\0" not in name, "bad symbol name")
        if ptr:
            strings[ptr:ptr+len(name)+1] = name+b"\0"
        if row in rows:
            # Preserve the original auxiliary record. Only the end-of-function
            # symbol ordinal may need remapping to its new output index.
            options = rows[row]
            number, ordinal, old = next((v for v in options if v[2] == aux), options[0])
            out.extend(pack("<III", number, ordinal, ptr))
            stats["inputSymbols"] += 1
            if n:
                require(n == 1 and old[:12] == aux[:12] and old[16:] == aux[16:],
                        "unknown auxiliary rewrite")
                end = 0xffffffff
                if old != aux:
                    end = uint(aux, 12)
                    require(typ == 32 and j < end <= image.count, "bad function end")
                    stats["functionEnds"] += 1
                out.extend(pack("<I", end))
        else:
            # Linker-defined names, absolute and discarded symbols, GNU type
            # changes, and .file chain indices. No executable data is allowed.
            require(n == 0 or (name == b".file" and cl == 103 and sec == -2 and
                               j < value <= image.count and n <= 3), "unknown file symbol")
            out.extend(pack("<III", 0xffffffff, len(name), ptr))
            out.extend(pack("<IhHBB", value, sec, typ, cl, n))
            out.extend(name+b"\0")
            stats["otherSymbols"] += 1
            if n:
                long = uint(aux, 4) if not uint(aux, 0) else 0
                filename = cstring(data, image.strings+long) if long else aux.rstrip(b"\0")
                require(re.fullmatch(rb"[ -~]{1,128}", filename) and
                        aux == (pack("<II", 0, long) if long else filename).ljust(n*18, b"\0"),
                        "unknown source filename record")
                if long:
                    strings[long:long+len(filename)+1] = filename+b"\0"
                out.extend(pack("<II", long, len(filename)) + filename + b"\0")
                stats["fileSymbols"] += 1
        stats["auxSymbols"] += n
    require(strings == data[image.strings:], "unaccounted long names")


def derive(root):
    image = Image((root / "elan.exe").read_bytes())
    data, index = inputs(root)
    stats = Counter()
    selected, order, rooms = place(image, root / "link.map", data, index, stats)
    padding, sentinels = gaps(image, rooms)
    blob = bytearray(64)
    blob.extend(image.data[:HEADER])
    rows = directory(blob, image, data, selected, order)
    osym = len(blob)
    symbol_plan(blob, image, rows, stats)
    opad = len(blob)
    for rva, n in padding:
        blob.extend(pack("<II", rva, n))
    pdata = image.segments[".pdata"][1]
    bases = len(image.bases())
    require(0 < bases <= 32768 and 0 < pdata <= 12*32768 and pdata % 12 == 0 and
            len(order) <= 1024, "table limits")
    pack_into("<8s14I", blob, 0, b"LAYOUT90", len(blob), len(image.data), HEADER,
              uint(image.data, image.strings), len(order), osym, 0, opad, len(padding), opad,
              sentinels[0], bases, pdata, sentinels[1])
    stats.update(inputs=len(data), members=len(order), symbols=image.count,
                 baseRelocations=bases, exceptionRows=pdata//12, codeGaps=len(padding),
                 nopBytes=sum(n for _, n in padding), layoutBytes=len(blob), bytes=len(image.data))
    profile = dict(schema=1, executable=catalog()["executable"], layout=digest(blob),
                   inputs=catalog()["link_inputs_sha256"], counts=dict(stats))
    return blob, profile


def encode(profile):
    return (json.dumps(profile, indent=2, sort_keys=True) + "\n").encode("ascii")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference", type=Path, help="GNU reference run with link.map and elan.exe")
    p.add_argument("output", type=Path, help="separate new directory")
    a = p.parse_args()
    root, dest = a.reference.resolve(strict=True), a.output.resolve()
    require(not dest.is_relative_to(root) and not dest.exists(), "separate new output folder")
    blob, profile = derive(root)
    result = encode(profile)
    require(result == PROFILE.read_bytes(), "wrong reference layout")
    dest.mkdir(parents=True)
    with (dest / LAYOUT).open("xb") as f:
        f.write(blob)
    with (dest / PROFILE.name).open("xb") as f:
        f.write(result)
    print(result.decode("ascii").strip())
    print("Verified Elan layout")


if __name__ == "__main__":
    main()
