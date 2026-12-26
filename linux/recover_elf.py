#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Recover assembly for the project's LLVM x86-64 ELF relocatable modules."""
from collections import defaultdict
import re
import struct

from assembly_export import require
from x86_recovery import Emitter, addrsig, cstring, identifier, literals, plus


ATTR = {0: "", 2: "a", 3: "aw", 6: "ax", 0x12: "aM", 0x32: "aMS"}
POSTFIX = {2: "", 4: "@PLT", 42: "@GOTPCREL"}
ADDRSIG = 0x6FFF4C03
POOL = re.compile(r"\.LCPI(\d+)_(\d+)")


class Elf:
    def __init__(self, raw):
        fields = struct.unpack_from("<16s2HL3QL6H", raw)
        ident, ty, machine, version, entry, ph, pos, flags, hs, ps, np, ss, count, strings = fields
        require(ident == b"\x7fELF\x02\x01\x01" + bytes(9)
                and (ty, machine, version, entry, ph, flags) == (1, 62, 1, 0, 0, 0)
                and (hs, ps, np, ss, strings) == (64, 0, 0, 64, 1)
                and 4 < count < 0xff00 and pos + count*64 == len(raw),
                "expected a standard x86-64 ELF relocatable module")
        self.headers = list(struct.iter_unpack("<LL4Q2L2Q", raw[pos:]))
        self.data, self.rels = [], {}
        for h in self.headers:
            _, kind, _, address, start, size, link, index, align, width = h
            require(kind in (0, 1, 2, 3, 4, 8, ADDRSIG) and not address and size <= 128*1024**2
                    and align in (0, 1, 2, 4, 8, 16) and (kind == 8 or start + size <= pos),
                    "bad ELF section bounds or type")
            data = raw[start:start+size] if kind != 8 else b""
            self.data.append(data)
            if kind == 4:
                require(0 < index < count and self.headers[index][1] == 1 and index not in self.rels
                        and link == count-1 and width == 24 and size % 24 == 0, "invalid RELA table")
                self.rels[index] = [(at, info >> 32, info & 0xffffffff, value)
                                    for at, info, value in struct.iter_unpack("<QQq", data)]
        require(self.headers[1][1] == 3 and self.headers[-1][1] == 2 and self.headers[-1][6] == 1
                and self.headers[-1][9] == 24 and len(self.data[-1]) % 24 == 0, "unsupported ELF tables")
        table = self.data[strings]
        self.names = [cstring(table, h[0]) for h in self.headers]
        require(self.names[:3] == ["", ".strtab", ".text"] and not self.data[2]
                and self.names[-2:] == [".llvm_addrsig", ".symtab"], "unexpected ELF layout")
        self.symbols = []
        self.labels = defaultdict(dict)
        for i, (off, info, other, idx, value, size) in enumerate(
                struct.iter_unpack("<LBBHQQ", self.data[-1])):
            name = cstring(table, off)
            require(not other and info in (0, 1, 2, 3, 4, 16, 17, 18), "unknown ELF symbol")
            if i == 0:
                require(not (name or info or idx or value or size), "invalid null symbol")
            elif i == 1:
                require(info == 4 and idx == 0xfff1, "missing ELF file symbol")
                self.filename = name
            elif info == 3:
                require(0 < idx < count and not (name or value or size), "bad section symbol")
            else:
                identifier(name)
                if idx:
                    require(0 < idx < count and self.headers[idx][1] in (1, 8)
                            and value + size <= self.headers[idx][5] and value not in self.labels[idx],
                            "unsupported ELF definition")
                    self.labels[idx][value] = name, info, size
                else:
                    require(info == 16 and not (value or size), "unexpected ELF external")
            self.symbols.append((name, info, idx))
        require(len(self.symbols) >= 2, "missing ELF symbol table")

    def ref(self, number, addend=0, suffix=""):
        require(1 < number < len(self.symbols), "bad ELF relocation symbol")
        name, info, idx = self.symbols[number]
        if info == 3:
            # For STT_SECTION, retain named local functions and data when possible.
            # A global function must use a local alias for its jump-table entries.
            first = self.labels[idx].get(0)
            name = first[0] if first and first[1] < 16 else f".Lsec{idx}"
            suffix = ""
        return plus(name + suffix, addend)

    def constants(self):
        """Reopen merged literal pools at the functions that introduced their labels."""
        pools, skipped = defaultdict(list), set()
        for idx, labels in self.labels.items():
            if (not labels or not self.names[idx].startswith(".rodata.cst")
                    or not all(POOL.fullmatch(t[0]) for t in labels.values())):
                continue
            require(idx not in self.rels and 0 in labels, "unexpected constant-pool layout")
            skipped.add(idx)
            items = sorted(labels.items())
            ends = [x[0] for x in items[1:]] + [len(self.data[idx])]
            for (offset, (name, info, _)), end in zip(items, ends):
                require(info == 0, "unexpected constant-pool symbol")
                fn = int(POOL.fullmatch(name)[1])
                pools[fn].append((idx, name, offset, end))
        return pools, skipped


def recover(raw, decoder):
    obj = Elf(raw)
    output = Emitter(decoder, obj.filename)
    emit = output.emit
    pools, skipped = obj.constants()
    output.counts.update(sections=len(obj.headers), relocations=sum(map(len, obj.rels.values())))
    function = 0
    for i, header in enumerate(obj.headers):
        section = obj.names[i]
        kind, flags, size, align, width = header[1], header[2], header[5], header[8], header[9]
        data = obj.data[i]
        refs = obj.rels.get(i, ())
        if kind == ADDRSIG:
            output.lines.extend(addrsig(data, obj.ref))
            continue
        if kind not in (1, 8) or i == 2:
            continue
        if section != ".note.GNU-stack":
            identifier(section)
        executable = section.startswith(".text.")
        require(flags in ATTR and align and width in (0, 1, 4, 8, 16, 32)
                and bool(flags & 4) == executable and (kind == 1 or not refs),
                "unsupported ELF section")
        if i in skipped:
            continue
        emit("")
        if executable:
            for idx, name, lower, upper in pools.pop(function, ()):
                h = obj.headers[idx]
                emit(f'\t.section {obj.names[idx]},"aM",@progbits,{h[9]}')
                if not lower:
                    emit(f"\t.p2align {h[8].bit_length()-1}")
                emit(name + ":")
                output.lines.extend(literals(obj.data[idx][lower:upper]))
            function += 1

        labels = obj.labels[i]
        # A first definition in the data section registers the symbol before the
        # section switch. This order matters for the local ELF symbol indices.
        if 0 in labels and labels[0][1] in (1, 17):
            emit(f"\t.type {labels[0][0]},@object")
        form = "nobits" if kind == 8 else "progbits"
        suffix = f",{width}" if width else ""
        emit(f'\t.section {section},"{ATTR[flags]}",@{form}{suffix}')
        if align > 1:
            emit(f"\t.p2align {align.bit_length()-1}")
        emit(f".Lsec{i}:")

        def label(offset):
            name, info, length = labels[offset]
            if info >= 16:
                emit("\t.globl " + name)
            if info and (offset or info % 16 == 2):
                emit("\t.type " + name + (",@function" if info % 16 == 2 else ",@object"))
            emit(name + ":")
            if info:
                emit(f"\t.size {name},{length}")

        if 0 in labels:
            label(0)
        if executable:
            def target(ref, end):
                at, number, form, addend = ref
                require(form in POSTFIX and data[at:at+4] == bytes(4), "unknown ELF text relocation")
                return obj.ref(number, addend + end - at, POSTFIX[form])

            output.instructions(i, data, refs, target)
        elif not data:
            if size:
                emit(f"\t.zero {size}")
        else:
            pos = 0
            events = list(refs) + [(off, 0, 0, 0) for off in labels if off]
            for at, number, form, value in sorted(events):
                require(pos <= at <= size, "overlapping ELF data references")
                output.lines.extend(literals(data[pos:at]))
                if not form and not number and at in labels:
                    label(at)
                    pos = at
                    continue
                length = 8 if form == 1 else 4
                require(form in (1, 2) and data[at:at+length] == bytes(length), "bad ELF data reference")
                expr = obj.ref(number, value)
                emit("\t.quad " + expr if form == 1 else "\t.long " + expr + " - .")
                pos = at + length
            output.lines.extend(literals(data[pos:]))
    require(not pools, "unmatched LLVM constant-pool label")
    return output.finish(), output.counts
