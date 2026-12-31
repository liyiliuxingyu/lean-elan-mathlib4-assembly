#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compute the pinned Elan 4.2.4 GNU layout. Never include executable bytes in the map."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from struct import pack, unpack_from

from elan_elf import sha, require, write

CONTENT = {".init", ".text", ".fini", ".rodata", ".gcc_except_table", ".init_array",
           ".fini_array", ".data.rel.ro", ".data", ".tdata"}
GENERATED = {".plt", ".got", ".rela.dyn", ".rela.plt"}
ELAN = "4cb8ba6c87a7a55a1a5bac82484a1602cf0a6071612ddf3f06621a7381551c71"
RELAX = 1 << 31


def sections(data):
    require(data[:7] == b"\x7fELF\x02\x01\x01", "ELF64")
    start, = unpack_from("<Q", data, 40)
    size, count, names = unpack_from("<HHH", data, 58)
    require(size == 64 and names < count and start+size*count <= len(data), "section table")
    headers = [unpack_from("<IIQQQQIIQQ", data, start+i*64) for i in range(count)]
    pos, length = headers[names][4:6]
    strings = data[pos:pos+length]
    return [(strings[h[0]:strings.index(0, h[0])].decode(), *h[1:]) for h in headers]


def symbols(data, table, names):
    strings = data[names[4]:names[4]+names[5]]
    for pos in range(table[4], table[4]+table[5], 24):
        n, *info = unpack_from("<IBBHQQ", data, pos)
        yield (strings[n:strings.index(0, n)].decode(), *info)


def relocations(data, table):
    for pos in range(table[4], table[4]+table[5], 24):
        off, info, add = unpack_from("<QQq", data, pos)
        yield off, info >> 32, info & 0xffffffff, add


def mapped(text):
    """Only use the live part of the GNU map, after discarded sections."""
    active = key = None
    body = text.split("Linker script and memory map\n", 1)[1]
    for line in body.splitlines():
        if line.startswith("."):
            active, key = line.split()[0], None
            if active not in CONTENT | {".tbss", ".bss"}:
                active = None
            continue
        if active is None:
            continue
        if line.startswith((" .", " *fill*")):
            key = line.split()[0]
            line = line[len(key)+1:]
        if key is None:
            continue
        fields = line.split()
        if len(fields) >= 2 and all(x.startswith("0x") for x in fields[:2]):
            yield active, key, int(fields[0], 16), int(fields[1], 16), fields[2] if len(fields) > 2 else None
            key = None


class Input:
    def __init__(self, group, first, last, data, digest):
        require(len(data) == last-first and sha(data) == digest, group)
        self.group, self.first, self.raw = group, first, data
        self.secs = sections(data)
        self.names = defaultdict(list)
        self.rels, self.rows, self.pieces, self.syms = {}, {}, [], []
        for idx, s in enumerate(self.secs):
            self.names[s[0]].append(idx)
            if s[1] == 4:
                require(s[7] not in self.rels, "duplicate RELA section")
                self.rels[s[7]] = idx
            if s[1] == 2:
                self.syms = list(symbols(data, s, self.secs[s[6]]))


def inputs(folder, table, link_map):
    index, items, holes = {}, {}, []
    for key, name, start, end, h, i in json.loads((folder/"Slots.json").read_bytes()):
        if key == "L174":
            continue  # second occurrence of libgcc.a
        ref = table[key]["name"]+("("+name+")" if start else "")
        require(ref not in index, "ambiguous GNU archive member")
        index[ref] = key, start, end, h, i
    for dest, name, addr, size, ref in mapped(link_map):
        if name == "*fill*":
            holes.append((dest, addr, size))
            continue
        if ref is not None:
            ref = ref.rsplit("/", 1)[-1]  # original capture or flat GNU replay
        if ref not in index:
            require(not size, ref)
            continue
        key, start, end, digest, i = index[ref]
        if i not in items:
            data = (folder/"Objects"/f"{i:04d}.o").read_bytes()
            items[i] = Input(key, start, end, data, digest)
        obj = items[i]
        indices = obj.names[name]
        if not size and len(indices) != 1:
            continue
        idx, = indices
        require(idx not in obj.rows, "duplicate allocation")
        obj.rows[idx] = dest, addr, size
    return items, holes


def chunks(data, s):
    """The fixed map has suffix folding only in the byte-aligned string pool."""
    if s[2] & 32:
        if s[8] != 1:
            yield 0, data
        else:
            pos = 0
            while pos < len(data):
                end = data.index(0, pos)+1
                yield pos, data[pos:end]
                pos = end
    else:
        for pos in range(0, len(data), s[9]):
            yield pos, data[pos:pos+s[9]]


def merged(image, items):
    """Resolve each SHF_MERGE value to an actual input fragment. Copy it from that object."""
    source, origins, spans, assigned = defaultdict(dict), {}, {}, {}
    for i, obj in items.items():
        for idx, (dest, addr, n) in obj.rows.items():
            s = obj.secs[idx]
            if not s[2] & 16:
                continue
            require(dest == ".rodata" and idx not in obj.rels, "merge candidate")
            g = s[0], s[8], s[9]
            if n:
                require(g not in spans, "merge pool")
                spans[g] = addr, n
            parts = list(chunks(obj.raw[s[4]:s[4]+s[5]], s))
            for skip, part in parts:
                source[g].setdefault(part, (i, idx, skip))
            origins[i, idx] = g, parts
    for g, (a, size) in spans.items():
        blob, pos = image[a:a+size], 0
        while pos < size:
            if g[0] == ".rodata.str1.1":
                end = blob.index(0, pos)+1
            elif g[0].startswith(".rodata.str"):
                end = size
            else:
                end = pos+g[2]
            part = blob[pos:end]
            i, idx, skip = source[g][part]
            items[i].pieces.append((idx, skip, a+pos, a+pos, len(part), 0, b""))
            assigned[g, part] = a+pos
            pos = end
    choices = {}
    for (i, idx), (g, parts) in origins.items():
        a, size = spans[g]
        blob = image[a:a+size]
        for off, part in parts:
            if (g, part) in assigned:
                matches = [assigned[g, part]]
            else:
                require(g[0] == ".rodata.str1.1" and part in blob, "string suffix")
                matches, start = [], 0
                while (at := blob.find(part, start)) >= 0:
                    matches.append(a+at)
                    start = at+1
            if g[0].startswith(".rodata.str") and g[0] != ".rodata.str1.1":
                for j in range(len(part)):
                    choices[i, idx, off+j] = [matches[0]+j]
            else:
                choices[i, idx, off] = matches
    return choices


class Dynamic:
    """Build address candidates from the real dynamic symbols and relocation targets."""
    def __init__(self, image, sec):
        names = list(symbols(image, sec[".dynsym"], sec[".dynstr"]))
        got = sec[".got"]
        self.local = defaultdict(list)
        self.imports, self.stub, self.jump = {}, {}, []
        slots = {}
        self.counts = Counter()
        for section in (".rela.dyn", ".rela.plt"):
            for pos, idx, kind, add in relocations(image, sec[section]):
                self.counts[kind] += 1
                name = names[idx][0]
                if kind == 7:
                    require(pos == got[3]+24+len(self.jump)*8, "JUMP_SLOT")
                    self.jump.append(idx)
                    self.stub[name] = sec[".plt"][3]+len(self.jump)*16
                elif kind == 6:
                    self.imports[name] = pos
                    slots[pos] = idx | RELAX
                elif kind == 8 and got[3] <= pos < got[3]+got[5]:
                    self.local[add].append(pos)
                    slots[pos] = add
                else:
                    require(kind == 8, "dynamic relocation")
        self.slot = [slots[p] for p in range(got[3]+24+8*len(self.jump), got[3]+got[5], 8)]
        require(len(self.slot) == len(slots), "GOT extent")


def resolve(image, sec, items, dynamic, tls, stats):
    """Assign symbol VAs, never patched instruction bytes or PC-relative displacements."""
    pools = merged(image, items)
    base, globals_ = {}, {}
    markers = {name: value for name, attr, vis, idx, value, length in
               symbols(image, sec[".symtab"], sec[".strtab"])
               if name in ("__TMC_END__", "__EH_FRAME_BEGIN__", "_DYNAMIC")}

    def address(i, idx, value, attr):
        return base[i, idx]+value-(sec[".tdata"][3] if attr & 15 == 6 else 0)

    for i, obj in items.items():
        for idx, (dest, addr, n) in obj.rows.items():
            if not obj.secs[idx][2] & 16:
                base[i, idx] = addr
        for name, attr, vis, idx, value, size in obj.syms:
            if attr >> 4 and (i, idx) in base:
                va = address(i, idx, value, attr)
                require(globals_.setdefault(name, va) == va, "ambiguous global "+name)

    def choose(options, check):
        # Multiple aliases can own different GOT slots with the same addend.
        # The GNU reference selects among independently enumerated addresses.
        if len(options) > 1:
            stats["ambiguous"] += 1
        hit, = [x for x in options if check(x)]
        return hit

    for i, obj in items.items():
        for ix, (dest, addr, n) in obj.rows.items():
            s = obj.secs[ix]
            if not n or dest not in CONTENT or s[2] & 16:
                continue
            require(n == s[5], "section size")
            start = addr-sec[dest][3]+sec[dest][4]
            idx_rela = obj.rels.get(ix, 0)
            bound = bytearray()
            last = None
            for off, sid, kind, add in relocations(obj.raw, obj.secs[idx_rela]):
                name, attr, vis, idx, value, _ = obj.syms[sid]
                where, pos = addr+off, start+off
                require(off+(8 if kind == 1 else 4) <= n, "relocation field")
                expected, = unpack_from("<q" if kind == 1 else "<i", image, pos)
                stats["reloc_"+str(kind)] += 1
                stats["code_rela" if s[2] & 4 else "data_rela"] += 1
                direct = None
                if (i, idx) in base:
                    direct = address(i, idx, value, attr)
                elif idx and obj.secs[idx][2] & 16:
                    bias = add+(4 if dest == ".text" and kind == 2 else 0) if attr & 15 == 3 else 0
                    options = pools[i, idx, value+bias]
                    direct = choose(options, lambda va: va-bias+add-(where if kind == 2 else 0) == expected)-bias
                elif idx and obj.secs[idx][0] in (".tm_clone_table", ".eh_frame"):
                    direct = markers["__TMC_END__" if obj.secs[idx][0] == ".tm_clone_table" else "__EH_FRAME_BEGIN__"]
                elif name in globals_:
                    direct = globals_[name]
                elif name in markers:
                    direct = markers[name]
                elif kind == 4:
                    direct = dynamic.stub[name]
                flag = 0
                if last is not None:
                    require((off, kind, name, add) == (last, 4, "__tls_get_addr", -4), "TLS partner")
                    last = None
                    target = direct
                elif kind == 1:
                    target = direct
                    require(target+add == expected, "R_X86_64_64")
                elif kind in (2, 4):
                    target = direct
                    require(target+add-where == expected, "PC-relative relocation")
                elif kind in (9, 41, 42):
                    if obj.raw[s[4]+off-2] == 0x8b and direct is not None:
                        flag, target = RELAX, direct
                        stats["relaxed_mov"] += 1
                    elif direct is not None:
                        target = choose(dynamic.local[direct], lambda va: va+add-where == expected)
                    else:
                        target = dynamic.imports[name]
                    require(target+add-where == expected, "GOT slot")
                elif kind in (19, 20):
                    require(add == -4, "TLS addend")
                    last = off+(8 if kind == 19 else 5)
                    target = direct
                    if kind == 19:
                        require(target-tls == unpack_from("<i", image, pos+8)[0], "TLSGD")
                else:
                    require(kind in (21, 22), "relocation kind")
                    target = direct
                    require(target-tls+(add if kind == 21 else 0) == expected, "TLS offset")
                require(0 <= target < RELAX, "address")
                bound += pack("<II", sid, target | flag)
            require(last is None, "missing TLS pair")
            obj.pieces.append((ix, 0, addr, start, n, idx_rela, bytes(bound)))
            if s[2] & 4:
                stats["exec_sections"] += 1
                stats["input_code"] += n


def metadata(image, sec):
    """Write only the complement of the 14 reconstructed sections."""
    rest, cursor = [], 0
    for name in sorted(CONTENT | GENERATED, key=lambda k: sec[k][4]):
        s = sec[name]
        require(cursor <= s[4] and s[1] != 8, "section overlap")
        if cursor < s[4]:
            rest.append((cursor, image[cursor:s[4]]))
        cursor = s[4]+s[5]
    rest.append((cursor, image[cursor:]))
    return rest


def generate(folder, image, map_text, output):
    require(sha(image) == ELAN, "unrecognized binary")
    sec = {s[0]: s for s in sections(image)}
    require({k for k, s in sec.items() if s[2] & 4} == {".init", ".plt", ".text", ".fini"}, "executable ranges")
    table = json.loads((folder/"Plan.json").read_bytes())
    keys = sorted(k for k in table if "name" in table[k])
    items, holes = inputs(folder, table, map_text)
    stats = Counter()
    meta = metadata(image, sec)
    dyn = Dynamic(image, sec)
    tls = sec[".tbss"][3]+sec[".tbss"][5]-sec[".tdata"][3]
    resolve(image, sec, items, dyn, tls, stats)
    nop = [(addr, n) for section, addr, n in holes if section == ".text" and n]
    require(all(1 <= n <= 15 for addr, n in nop), "linker NOP")
    total = sum(len(obj.pieces) for obj in items.values())
    nrel = stats["code_rela"]+stats["data_rela"]
    delta = sec[".got"][3]-sec[".got"][4]
    header = pack("<8s20I32s", b"ELANPIE1", len(keys), len(items), total, nrel, len(image),
                  len(meta), len(nop), len(dyn.slot), len(dyn.jump), dyn.counts[8], dyn.counts[6],
                  tls, sec[".plt"][3], sec[".got"][3], sec[".dynamic"][3], sec[".rela.dyn"][4],
                  sec[".rela.plt"][4], sec[".init_array"][3], sec[".data"][3]+sec[".data"][5],
                  delta, bytes.fromhex(ELAN))
    record = bytearray(header)
    for pos, body in meta:
        record += pack("<II", pos, len(body))+body
    for pos, n in nop:
        record += pack("<II", pos, n)
    for t in dyn.jump+dyn.slot:
        record += pack("<I", t)
    rows = ["input\tobject\tindex\tskip\tva\tfile_offset\tbytes\trelocations\tsection"]
    used = set()
    for key in keys:
        entry = table[key]
        active = sorted((i, v) for i, v in items.items() if v.group == key)
        record += pack("<II32s", entry["bytes"], len(active), bytes.fromhex(entry["sha256"]))
        for i, obj in active:
            require(i not in used, "duplicate object")
            used.add(i)
            record += pack("<IIII", obj.first, len(obj.raw), len(obj.secs), len(obj.pieces))
            for idx, skip, va, pos, n, rela, bindings in obj.pieces:
                require(skip+n <= obj.secs[idx][5] and len(bindings) % 8 == 0, "piece extent")
                record += pack("<7I", idx, skip, va, pos, n, rela, len(bindings)//8)+bindings
                rows.append(f"{key}\t{i:04d}\t{idx}\t{skip}\t{va:08x}\t{pos:08x}\t{n}\t"
                            f"{len(bindings)//8}\t{obj.secs[idx][0]}")
    require(len(used) == len(items) == 109 and len(keys) == 172, "link inventory")
    stats.update(inputs=len(keys), objects=len(used), pieces=total, relocs=nrel, image=len(image),
                 metadata=sum(len(body) for _, body in meta), layout=len(record), nops=len(nop),
                 nop_bytes=sum(v for _, v in nop), plt=sec[".plt"][5], plt_slots=len(dyn.jump),
                 got_slots=len(dyn.slot), dynamic_relative=dyn.counts[8], glob_dat=dyn.counts[6],
                 tls=tls, dyn_relocs=sum(dyn.counts.values()))
    stats["exec_bytes"] = stats["input_code"]+stats["nop_bytes"]+stats["plt"]
    require(stats["exec_bytes"] == sum(s[5] for s in sec.values() if s[2] & 4), "executable coverage")
    output.mkdir(parents=True)
    write(output/"Elan.emap", record)
    write(output/"Inputs.txt", ("\n".join(keys)+"\n").encode())
    write(output/"Sections.tsv", ("\n".join(rows)+"\n").encode())
    report = dict(counts=dict(stats), layout_sha256=sha(record), image_sha256=sha(image),
                  rebuilt={k: sec[k][5] for k in CONTENT | GENERATED},
                  metadata=[(pos, len(body)) for pos, body in meta])
    write(output/"Link.json", (json.dumps(report, indent=2, sort_keys=True)+"\n").encode())
    print("PASS", sha(record), len(record), "bytes", stats["exec_bytes"], "executable bytes",
          nrel, "input relocations", stats["dyn_relocs"], "dynamic relocations")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="output of tools/elan_elf.py")
    parser.add_argument("reference", type=Path, help="pinned ELF from the GNU replay")
    parser.add_argument("map", type=Path, help="GNU link map from capture or flat replay")
    parser.add_argument("output", type=Path, help="new directory")
    a = parser.parse_args()
    generate(a.folder, a.reference.read_bytes(), a.map.read_text(encoding="utf-8"), a.output)
