#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Recover assembly for the project's LLVM AMD64 COFF modules."""
import struct

from assembly_export import require
from preassemble import COFF_MARKER
from x86_recovery import Emitter, addrsig, cstring, identifier, literals, plus


ATTR = {".text": "xr", ".rdata": "dr", ".data": "dw", ".bss": "bw",
        ".xdata": "dr", ".pdata": "dr", ".debug": "dr"}
SELECT = {1: "one_only", 2: "discard"}


class Coff:
    def __init__(self, raw):
        machine, count, _, pos, symbols, opt, flags = struct.unpack_from("<HHLLLHH", raw)
        require(machine == 0x8664 and opt == flags == 0 and 3 < count < 32768
                and 20 + 40 * count <= pos and pos + symbols * 18 + 4 <= len(raw),
                "expected a regular AMD64 COFF object")
        strings = raw[pos + symbols * 18:]
        require(len(strings) == struct.unpack_from("<L", strings)[0], "COFF string table size")
        self.sections, self.symbols, self.order, self.keys = {}, {}, {}, {}
        self.filename = None
        for i in range(1, count + 1):
            h = struct.unpack_from("<8s6L2HL", raw, 20 + (i-1) * 40)
            name, virtual, address, size, off, reloc, lines, nrel, nlines, flags = h
            name = name.rstrip(b"\0").decode("ascii")
            if name.startswith("/"):
                name = cstring(strings, int(name[1:]))
            identifier(name)
            require(not (virtual or address or lines or nlines) and size <= 128 * 1024**2
                    and (not off or off + size <= pos) and (not nrel or 0 < reloc <= pos - 10*nrel)
                    and (not size or off or name.startswith(".bss")), "bad COFF section bounds")
            refs = list(struct.iter_unpack("<LLH", memoryview(raw)[reloc:reloc + nrel*10]))
            self.sections[i] = name, flags, size, raw[off:off + size] if off else b"", refs

        # Auxiliary records preserve the original section creation order. LLVM moves
        # associative COMDATs to the end of the section list, but not the symbol list.
        number, feat = 0, 0
        while number < symbols:
            start = pos + number * 18
            name, value, idx, ty, storage, aux = struct.unpack_from("<8sLhHBB", raw, start)
            require(not value and number + aux < symbols, "unsupported COFF symbol")
            if name[:4] == bytes(4):
                name = cstring(strings, int.from_bytes(name[4:], "little"))
            else:
                name = name.rstrip(b"\0").decode("ascii")
            record = raw[start + 18:start + 18 * (aux + 1)]
            if idx == -2:
                require(name == ".file" and storage == 103 and aux and not self.filename,
                        "unexpected file record")
                self.filename = record.rstrip(b"\0").decode("ascii")
            elif idx == -1:
                require(name == "@feat.00" and storage == 3 and not ty and not aux,
                        "unknown absolute symbol")
                feat += 1
            elif aux:
                require(idx in self.sections and idx not in self.order and storage == 3 and aux == 1
                        and not ty and name == self.sections[idx][0], "wrong COFF section symbol")
                length, refs, lines, _, parent, mode, _, high = struct.unpack("<LHHLhBBh", record)
                require(not (lines or high) and length == self.sections[idx][2]
                        and refs == len(self.sections[idx][4]) and mode in (0, 1, 2, 5)
                        and (parent == idx or mode == 5), "unexpected auxiliary section record")
                self.order[idx] = (mode, parent)
                self.symbols[number] = f".Lsec{idx}"
            else:
                require(storage in (2, 3) and ty in (0, 32) and (not idx or idx in self.sections),
                        "unexpected symbol type")
                self.symbols[number] = identifier(name)
                if idx:
                    require(idx not in self.keys, "expected a single definition per section")
                    self.keys[idx] = name, ty, storage
            number += aux + 1
        require(feat == 1 and self.filename and len(self.order) == count, "incomplete COFF metadata")

    def ref(self, number, addend=0):
        require(number in self.symbols, "bad relocation symbol")
        return plus(self.symbols[number], addend)


def signed(data, start, width):
    require(0 <= start <= len(data) - width, "relocation outside section")
    return int.from_bytes(data[start:start+width], "little", signed=True)


def recover(raw, decoder):
    obj = Coff(raw)
    output = Emitter(decoder, obj.filename, COFF_MARKER)
    emit = output.emit
    for idx, (selection, parent) in obj.order.items():
        section, flags, size, data, refs = obj.sections[idx]
        output.counts.update(sections=1, relocations=len(refs))
        if idx <= 3:
            require(section == (".text", ".data", ".bss")[idx-1] and not size and not refs,
                    "expected empty default sections")
            continue
        if section == ".llvm_addrsig":
            require(not refs and not selection, "unexpected address-significance section")
            output.lines.extend(addrsig(data, obj.ref))
            continue
        kind = section.split("$", 1)[0]
        require(kind in ATTR and 0 < (flags >> 20 & 15) <= 5 and bool(flags & 0x20) == (kind == ".text"),
                "unsupported COFF section")
        key, ty, storage = obj.keys.get(idx, (None, 0, 3))
        suffix = ""
        if selection == 2 and not key:
            # .xdata and .pdata have no public COMDAT key. Adding one creates
            # extra symbols and changes all subsequent relocation indices.
            suffix = "\n\t.linkonce discard"
        elif selection in SELECT:
            require(key, "missing COMDAT key")
            suffix = f",{SELECT[selection]},{key}"
        elif selection == 5:
            require(parent in obj.keys, "missing parent section")
            suffix = ",associative," + obj.keys[parent][0]
        emit("")
        if ty:
            emit(f"\t.def {key}; .scl {storage}; .type {ty}; .endef")
        emit(f'\t.section {section},"{ATTR[kind]}"' + suffix)
        if storage == 2:
            emit("\t.globl " + key)
        emit(f"\t.p2align {(flags >> 20 & 15) - 1}")
        emit(f".Lsec{idx}:")
        if key:
            emit(key + ":")
        if kind == ".text":
            def target(ref, end):
                offset, number, form = ref
                require(form == 4, "expected IMAGE_REL_AMD64_REL32")
                # COFF counts from the end of the displacement. x86 counts from
                # the end of the instruction, including any following immediate.
                return obj.ref(number, signed(data, offset, 4) + end - offset - 4)

            output.instructions(idx, data, refs, target)
        elif not data:
            require(not refs, "relocation in an empty section")
            if size:
                emit(f"\t.zero {size}")
        else:
            pos = 0
            for offset, number, form in refs:
                require(pos <= offset and form in (1, 3, 4), "unexpected data relocation")
                output.lines.extend(literals(data[pos:offset]))
                width = 8 if form == 1 else 4
                value = signed(data, offset, width)
                if form == 4:
                    emit("\t.long " + obj.ref(number, value - 4) + " - .")
                else:
                    emit(("\t.quad " if form == 1 else "\t.rva ") + obj.ref(number, value))
                pos = offset + width
            output.lines.extend(literals(data[pos:]))
    return output.finish(), output.counts
