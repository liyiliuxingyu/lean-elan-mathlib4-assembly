# SPDX-License-Identifier: Apache-2.0
"""Small GNU ar and AMD64 COFF helpers for the pinned Windows Elan build.

The import emitter uses DLL and function names, not instructions from an
existing import library. Reframe the assembler's sections and relocations
to match GNU's symbol order, auxiliary entries and alignment conventions.
"""
import io
import re
import struct

from elan_c import members, require
from native_archive import write_member
from preassemble import COFF_MARKER, SOURCE_NAME

IMPORT = "libwindows.0.52.0.a"
IMPORT_SHA = "33f0f658b3d2108a4b7ba7809e2dcb5ad0431d9c474be5adc5efa2944f24f665"
PRNG = "libprng_a_"
NAMES = re.compile(r"([a-z0-9_]+_dll|libprng_a)_(h|t|s[0-9]{5})\.o")


def read_archive(raw):
    """Return (name, data-offset, bytes) and the ordered GNU symbol index."""
    entries = list(members(raw))
    require(entries and entries[0][0] == "/", "expected a 32-bit GNU symbol table")
    positions = {pos-60: i for i, (_, pos, _) in enumerate(entries)}
    header = entries[0][2]
    count = int.from_bytes(header[:4], "big")
    start = 4 * (count+1)
    require(start <= len(header), "truncated symbol offsets")
    strings = header[start:].split(b"\0")
    require(len(strings) > count and not any(strings[count:]), "bad index names")
    index = []
    for i, (pos,) in enumerate(struct.iter_unpack(">L", header[4:start])):
        require(pos in positions and strings[i], "unknown member or missing name")
        index.append((positions[pos], strings[i].decode("ascii")))
    return entries, index


def archive(objects, index, names=None):
    """Recreate an indexed GNU archive. No pre-existing archive data is copied."""
    count = len(objects)
    require(count and all(type(i) is int and 0 <= i < count and isinstance(s, str)
                          and s and "\0" not in s and s.isascii() for i, s in index), "bad symbol recipe")
    fields = b"".join(s.encode("ascii") + b"\0" for _, s in index)
    size = 4 * (len(index)+1) + len(fields)
    start = 8 + 60 + size + size % 2
    labels, strings = [], bytearray()
    if names is None:
        labels = [f"m{i:03}.o" for i in range(count)]
    else:
        require(len(names) == len(set(names)) == count and all(NAMES.fullmatch(n) for n in names),
                "bad import member names")
        for name in names:
            labels.append("/" + str(len(strings)))
            strings.extend(name.encode("ascii") + b"/\n")
        start += 60 + len(strings) + len(strings) % 2
    offsets = []
    for data in objects:
        offsets.append(start)
        start += 60 + len(data) + len(data) % 2
    table = struct.pack(">" + str(1 + len(index)) + "L", len(index),
                        *(offsets[i] for i, _ in index)) + fields
    out = io.BytesIO()
    out.write(b"!<arch>\n")
    write_member(out, "", table)
    if strings:
        write_member(out, "/", strings)
    for label, data in zip(labels, objects, strict=True):
        if names is None:
            write_member(out, label, data)
        else:
            # Offsets into // use /N without the trailing slash of a short name.
            out.write(f"{label:<16}{0:<12}{0:<6}{0:<6}{'644':<8}{len(data):<10}\x60\n".encode("ascii"))
            out.write(data)
            if len(data) % 2:
                out.write(b"\n")
    require(out.tell() == start, "bad archive size")
    return out.getvalue()


def coff(data):
    """Parse regular AMD64 COFF sections, symbols and short import relocations."""
    require(len(data) >= 20 and data[:2] == b"d\x86" and data[16:18] == b"\0\0", "bad AMD64 object")
    n = struct.unpack_from("<H", data, 2)[0]
    start, count = struct.unpack_from("<LL", data, 8)
    table = start + 18 * count
    require(20 + 40*n <= start <= table <= len(data)-4, "invalid COFF table offset")
    strings = data[table:]
    require(int.from_bytes(strings[:4], "little") == len(strings), "bad string table")

    def string(pos):
        end = strings.find(b"\0", pos)
        require(4 <= pos < end, "bad COFF string offset")
        return strings[pos:end]

    symbols = {}
    i = 0
    while i < count:
        k, val, idx, ty, storage, aux = struct.unpack_from("<8sLhHBB", data, start + i*18)
        name = string(int.from_bytes(k[4:], "little")) if k[:4] == bytes(4) else k.rstrip(b"\0")
        symbols[i] = name.decode("ascii"), val, idx, ty, storage
        i += 1 + aux
    require(i == count, "truncated auxiliary record")
    sections = []
    for i in range(n):
        pos = 20 + 40*i
        k = data[pos:pos+8].rstrip(b"\0")
        if k.startswith(b"/"):
            k = string(int(k[1:]))
        size, offset, rel, _, nr, _, flags = struct.unpack_from("<4L2HL", data, pos+16)
        require((not offset or offset+size <= start) and (not nr or rel and rel+10*nr <= start),
                "invalid section bounds")
        refs = []
        if k.startswith(b".idata$") or k == b".text":
            for at, ix, kind in struct.iter_unpack("<LLH", data[rel:rel+10*nr]):
                require(ix in symbols and at < size, "invalid import relocation")
                refs.append((at, symbols[ix][0], kind))
        sections.append((k.decode("ascii"), data[offset:offset+size] if offset else b"", flags, refs))
    return sections, list(symbols.values())


def role(name):
    match = NAMES.fullmatch(name)
    require(match, "unexpected import name")
    group, part = match.groups()
    sym = "libprng_a" if group == "libprng_a" else "lib" + group + "_a"
    return part[0], "_head_" + sym, "__" + sym + "_iname"


def import_label(name, original):
    kind = role(name)[0]
    if kind == "h":
        return ""
    sections = {s: v for s, v, _, _ in coff(original)[0]}
    if kind == "t":
        return sections[".idata$7"].rstrip(b"\0").decode("ascii")
    entry = sections[".idata$6"]
    require(entry[:2] == b"\0\0", "unexpected import hint")
    return entry[2:].rstrip(b"\0").decode("ascii")


def emit(name, label):
    """Write normal Intel-syntax assembly using RVA and REL32 relocations."""
    kind, head, tail = role(name)

    def segment(number, align=2):
        if name.startswith(PRNG) and number == 5 and kind != "t":
            align = 3
        return f'.section .idata${number},"dw"\n.p2align {align}\n'

    source = ".text\n.p2align 4\n"
    if kind == "h":
        require(label == "", "unexpected descriptor label")
        source += (segment(2) + f".globl {head}\n{head}:\n.rva .Lrc4\n.long 0,0\n.rva {tail}\n.rva .Lrc5\n"
                   + segment(5) + ".Lrc5:\n" + segment(4) + ".Lrc4:\n")
    elif kind == "t":
        require(re.fullmatch(r"[A-Za-z0-9_.-]+\.dll", label, re.I), "invalid DLL name")
        source += (segment(4) + ".quad 0\n" + segment(5) + ".quad 0\n" + segment(7) +
                   f'.globl {tail}\n{tail}:\n.asciz "{label}"\n.p2align 2\n')
    else:
        require(re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", label), "invalid import name")
        ptr = "__imp_" + label
        source = (f".text\n.p2align 2\n.globl {label}\n{label}:\njmp qword ptr [rip+{ptr}]\nnop\nnop\n"
                  + segment(7) + f".rva {head}\n" + segment(5) + f".globl {ptr}\n{ptr}:\n.rva .Lnm\n.long 0\n"
                  + segment(4) + ".rva .Lnm\n.long 0\n" + segment(6, 1) +
                  f'.Lnm:\n.short 0\n.asciz "{label}"\n.p2align 1\n')
    return COFF_MARKER + b"\t.intel_syntax noprefix\n" + SOURCE_NAME + source.encode("ascii")


def import_table(name, groups):
    kind, head, tail = role(name)
    full = name.startswith(PRNG)
    delta = 2 if full else 0
    file = [(".file", -2, 103, b"fake")]
    if full and kind == "h":
        file += [("hname", 6, 3, b""), ("fthunk", 5, 3, b"")]
    if full and kind != "s":
        file += [(label, i+1, 3, bytes(6)) for i, label in enumerate((".text", ".data", ".bss"))]
    if kind == "h":
        return file + [(".idata$2", 2+delta, 3, struct.pack("<LH", 20, 3)),
                       (".idata$4", 4+delta, 3, b""), (".idata$5", 3+delta, 3, b""),
                       (head, 2+delta, 2, b""), (tail, 0, 2, b"")]
    if kind == "t":
        if full:
            file += [(s, i, 3, struct.pack("<LH", len(v.rstrip(b"\0"))+1 if i == 6 else len(v), 0))
                     for i, (s, v, _, _) in enumerate(groups[3:], 4)]
        return file + [(tail, 4+delta, 2, b"")]
    func = groups[-1][1][2:].rstrip(b"\0").decode("ascii")
    table = ([(s, i+1, 3, b"") for i, (s, _, _, _) in enumerate(groups)] if full
             else [(".idata$6", 5, 3, b"")])
    return table + [(func, 1, 2, b""), ("__imp_"+func, 3+delta, 2, b""), (head, 0, 2, b"")]


def reframe(name, obj):
    """Keep assembled instruction/data bytes and all relocations. Only rebuild COFF metadata."""
    kind, _, _ = role(name)
    full = name.startswith(PRNG)
    sections, external = coff(obj)
    require(all(not data and not rel for key, data, _, rel in sections if key in (".data", ".bss")),
            "nonempty default section")
    groups = [s for s in sections if full or s[0] not in (".data", ".bss")]
    expected = {"h": "254", "t": "457", "s": "7546"}[kind]
    names = [".text"] + ([".data", ".bss"] if full else []) + [".idata$"+x for x in expected]
    require([s[0] for s in groups] == names, "wrong import layout")
    order = import_table(name, groups)
    require(sorted(k for k, _, c, _ in order if c == 2) ==
            sorted(k for k, _, _, _, c in external if c == 2), "different external symbols")
    symbols, strings = bytearray(), bytearray()
    ids = {}
    for key, part, storage, aux in order:
        ids[key] = len(symbols) // 18
        field = key.encode("ascii")
        if len(field) > 8:
            offset = 4 + len(strings)
            strings.extend(field + b"\0")
            field = struct.pack("<LL", 0, offset)
        symbols.extend(struct.pack("<8sLhHBB", field, 0, part, 0, storage, int(bool(aux))))
        if aux:
            symbols.extend(aux.ljust(18, b"\0"))
    offset = 20 + 40*len(groups)
    start = (offset + sum(len(v) for _, v, _, _ in groups) + 3) & ~3
    fields, data, rel = bytearray(), bytearray(), bytearray()
    for key, payload, flags, refs in groups:
        if kind == "s" and key.startswith(".idata$"):
            flags &= ~0x40
        if full and key in (".data", ".bss"):
            flags = (flags & ~0xf00000) | (0x300000 if kind == "s" else 0x500000)
        fields.extend(struct.pack("<8s6L2HL", key.encode("ascii"), 0, 0, len(payload),
                                  offset+len(data) if payload else 0, start+len(rel) if refs else 0,
                                  0, len(refs), 0, flags))
        data.extend(payload)
        for at, sym, ty in refs:
            rel.extend(struct.pack("<LLH", at, ids[sym], ty))
    header = struct.pack("<HHLLLHH", 0x8664, len(groups), 0, start+len(rel), len(symbols)//18, 0,
                         5 if kind == "t" else 4)
    return bytes(header + fields + data.ljust(start-offset, b"\0") + rel + symbols
                 + struct.pack("<L", 4+len(strings)) + strings)
