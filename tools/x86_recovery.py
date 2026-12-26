#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Intel instructions and symbolic references shared by the two Lean object readers."""
from collections import Counter
import ctypes as c
import re

from assembly_export import require
from preassemble import LLVM


class Decoder(LLVM):
    """LLVM's public disassembler gives x86 branch displacements, not target addresses."""
    def __init__(self, library, platform):
        super().__init__(library, platform)
        p, n, u = c.c_void_p, c.c_size_t, c.c_uint64

        def bind(name, result, *args):
            f = getattr(self.lib, "LLVM" + name)
            f.restype, f.argtypes = result, args
            return f

        bind("InitializeX86Disassembler", None)()
        self.dis = bind("CreateDisasm", p, c.c_char_p, p, c.c_int, p, p)(
            self.triple, None, 0, None, None)
        self.dispose = bind("DisasmDispose", None, p)
        # Alternate assembler printer (Intel), with immediate formatting enabled.
        require(self.dis and bind("SetDisasmOptions", c.c_int, p, u)(self.dis, 6),
                "LLVM could not create an x86-64 disassembler")
        self.read = bind("DisasmInstruction", n, p, p, u, u, p, n)
        self.buf = c.create_string_buffer(2048)

    def decode(self, data):
        raw = c.c_char_p(data)
        base = c.cast(raw, c.c_void_p).value
        offset = 0
        while offset < len(data):
            size = self.read(self.dis, base + offset, len(data) - offset, offset,
                             self.buf, len(self.buf))
            require(0 < size <= min(15, len(data) - offset),
                    f"undecodable x86-64 instruction at {offset:#x}")
            yield offset, size, self.buf.value.decode("ascii")
            offset += size

    def close(self):
        self.dispose(self.dis)
        super().close()


def cstring(table, offset):
    require(0 <= offset < len(table), "bad string table offset")
    end = table.find(b"\0", offset)
    require(end >= offset, "unterminated name")
    return table[offset:end].decode("ascii")


def identifier(name):
    require(re.fullmatch(r"[a-zA-Z_.$][a-zA-Z0-9_.$]*", name)
            and not name.startswith((".Lsec", ".Lbranch")), "unsupported name: " + name[:80])
    return name


def plus(symbol, addend):
    return symbol + (f"{addend:+d}" if addend else "")


def addrsig(blob, reference):
    yield "\t.addrsig"
    number = shift = 0
    for b in blob:
        number |= (b & 127) << shift
        shift += 7
        require(shift <= 35, "address-significance index too large")
        if b < 128:
            yield "\t.addrsig_sym " + reference(number)
            number = shift = 0
    require(not shift, "truncated address-significance index")


def literals(blob):
    """Only for non-executable sections. Keep ordinary ASCII strings easy to edit."""
    if not blob:
        return
    if not any(blob):
        yield f"\t.zero {len(blob)}"
    elif 4 <= len(blob) <= 1024 and blob[-1] == 0 and all(32 <= x < 127 for x in blob[:-1]):
        text = blob[:-1].decode("ascii").replace("\\", "\\\\").replace('"', '\\"')
        yield f'\t.asciz "{text}"'
    else:
        for pos in range(0, len(blob), 16):
            yield "\t.byte " + ", ".join(f"0x{x:02x}" for x in blob[pos:pos+16])


RIP = re.compile(r"\[rip[^\]]*\]")
DIRECT = re.compile(r"-?[0-9]+")


class Emitter:
    def __init__(self, decoder, filename, prefix=b""):
        require(re.fullmatch(r"[\w.-]+\.c", filename, re.ASCII), "unsupported source name")
        self.decoder = decoder
        self.counts = Counter()
        self.lines = [prefix.decode("ascii") + "\t.intel_syntax noprefix", f'\t.file\t"{filename}"']
        self.emit = self.lines.append

    def finish(self):
        return ("\n".join(self.lines) + "\n").encode("ascii")

    def instructions(self, index, data, relocations, target):
        # Decode at section offsets. Never turn text into a raw byte array.
        code, labels = [], {}
        refs = iter(relocations)
        ref = next(refs, None)
        branches = 0
        for start, length, text in self.decoder.decode(data):
            end = start + length
            parts = text.split(None, 1)
            op = parts[0]
            branch = op.startswith("j") or op == "call"
            if ref and ref[0] < end:
                require(start <= ref[0] <= end - 4, "misplaced instruction relocation")
                expression = target(ref, end)
                if "[rip" in text:
                    text = RIP.sub("[rip + " + expression + "]", text)
                else:
                    require(branch and length >= 5, "unknown relocation operand")
                    text = f"\t{op}\t{expression}"
                ref = next(refs, None)
            elif branch and len(parts) == 2 and DIRECT.fullmatch(parts[1]):
                dest = end + int(parts[1])
                label = labels.setdefault(dest, f".Lbranch{index}_{dest:x}")
                # A long branch need not shrink even if its final span fits in 8 bits.
                force = "{disp32} " if length >= 5 and op.startswith("j") else ""
                text = f"\t{force}{op}\t{label}"
                branches += 1
            elif "nop" in text and op in ("nop", "nopl", "nopw", "data16", "cs"):
                text = f"\t.nops {length}"
            code.append((start, text))
        require(ref is None, "unused text relocation")
        for start, text in code:
            if start in labels:
                self.emit(labels.pop(start) + ":")
            self.emit(text)
        require(not labels, "branch target is not an instruction boundary")
        self.counts.update(text_bytes=len(data), instructions=len(code), local_branches=branches,
                           text_relocations=len(relocations), functions=1)
