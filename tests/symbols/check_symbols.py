#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise symbols, linked string offsets, auxiliary slots and rejection paths."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from struct import pack, pack_into, unpack_from
import subprocess
from tempfile import TemporaryDirectory

from verify_symbols import require, symbols
from check import coff, elf
from compressed import sample


def change(obj, at, fmt, *values):
    out = bytearray(obj)
    pack_into("<"+fmt, out, at, *values)
    return bytes(out)


def symbol(name, index, kind, typ=0, extra=b""):
    require(len(extra) % 18 == 0, "auxiliary length")
    return pack("<8sIhHBB", name, 0, index, typ, kind, len(extra)//18)+extra


def with_coff(overflow=0, sel=5):
    base = coff(overflow=overflow)
    offset, = unpack_from("<I", base, 8)
    names = b"_suffix_name\0\x7fNULL_THUNK_DATA\0long-file-name-001.c\0"

    def pointer(value):
        return pack("<II", 0, names.index(value)+4)

    def file(body):
        return symbol(b".file", -2, 103, extra=body.ljust((len(body)+17)//18*18, b"\0"))

    section = pack("<IHHIHBBH", 10, 2, 0, 0x12345678, 2 if sel == 5 else 1, sel, 0, 0)
    fields = [symbol(b".text", 1, 3, extra=section), symbol(pointer(b"suffix_name"), 0, 2),
              symbol(b"beta", 0, 2), symbol(b"alias", 0, 105, extra=pack("<II10x", 2, 3)),
              symbol(b"funcname", 1, 2, 32, pack("<IIIIH", 0, 10, 0, 8, 0)),
              file(b"input.c"), file(b"x"*18+b".c"), file(b"y"*52+b".c"),
              file(pointer(b"long-file")), symbol(pointer(b"\x7fNULL"), 0, 104),
              symbol(b"mark", 2, 6), symbol(b"@symbol", -1, 3)]
    body = b"".join(fields)
    return (change(base[:offset], 12, "I", len(body)//18)+body+
            pack("<I", len(names)+4)+names)


def with_elf():
    data = bytearray(elf())
    base, = unpack_from("<Q", data, 40)
    sym, = unpack_from("<Q", data, base+3*64+24)
    initial, = unpack_from("<I", data, sym+48)
    pack_into("<IBBHQQ", data, sym+48, initial+1, 0x22, 2, 1, 2**63+39, 2**40+19)
    pack_into("<BBH", data, sym+72+4, 0x16, 0, 65521)
    return bytes(data)


def exercise(tool, root):
    totals = Counter()

    def run(*args, rc=0):
        p = subprocess.run([tool, *args], cwd=root, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=180)
        require(p.returncode == rc, (args, p.returncode, p.stderr[-200:]))
        if rc == 0 and args[0] != "--help":
            require(b"PASS - verified" in p.stdout, args)

    def accepted(obj):
        idx = totals["accepted"]
        raw = root/f"case {idx}.o"
        text = root/f"case {idx}.s"
        new = root/f"again {idx}.o"
        raw.write_bytes(obj)
        run("dump", raw, text)
        body = text.read_bytes()
        stats = symbols(obj, body)
        run("build", text, new)
        run("check", raw, text)
        both = [("dump", raw, text), ("build", text, new)]
        for args in both:
            run(*args, rc=1)
            totals["preserved"] += 1
        require(raw.read_bytes() == new.read_bytes() == obj and text.read_bytes() == body, idx)
        totals["accepted"] += 1
        return body, stats

    def reject(body, mode):
        src, out = root/"malformed input", root/"refused output"
        src.write_bytes(body)
        run(mode, src, out, rc=1)
        require(not out.exists() and src.read_bytes() == body, mode)
        totals["bad_object" if mode == "dump" else "bad_text"] += 1

    run("--help")
    c, e = with_coff(), with_elf()
    t, cstats = accepted(c)
    u, estats = accepted(e)
    require(cstats["file_refs"] == cstats["escaped"] == cstats["suffixes"] == 1 and
            cstats["file_records"] == 4 and cstats["different_section_lengths"] == 1, cstats)
    require(estats["section_names"] == estats["suffixes"] == 1, estats)
    for obj in [with_coff(sel=0), with_coff(sel=1), with_coff(sel=2), elf(),
                elf(code=[], data=[]), sample(b"string"*1000, [(5992, 2, 1, 0)])]:
        accepted(obj)
    _, large = accepted(with_coff(65536))
    require(large["data"] == 65536 and large["overflow"] == 1, large)

    at, count = unpack_from("<II", c, 8)
    for i, pos, fmt, val in [
        (0, 12, "H", 3), (0, 14, "H", 33), (0, 16, "B", 202), (0, 17, "B", 255),
        (1, 4, "H", 1), (1, 12, "H", 3), (1, 12, "H", 1), (1, 14, "B", 9),
        (1, 15, "B", 1), (1, 16, "H", 1), (2, 4, "I", 2), (2, 4, "I", 0xffffffff),
        (3, 0, "B", 35), (3, 6, "B", 33), (3, 12, "h", -2), (3, 12, "h", -3),
        (4, 17, "B", 0), (4, 12, "h", 2), (5, 0, "I", count), (5, 0, "I", 1),
        (5, 0, "I", 4), (5, 4, "I", 1), (5, 8, "B", 2), (5, 17, "B", 2),
        (6, 16, "B", 6), (7, 16, "H", 7), (7, 12, "I", count+1),
        (8, 12, "h", 2), (8, 14, "H", 32), (8, 17, "B", 4), (9, 0, "B", 9),
        (11, 1, "B", 0), (18, 10, "B", 107), (18, 4, "I", 0xffffffff),
    ]:
        reject(change(c, at+18*i+pos, fmt, val), "dump")
    base, = unpack_from("<Q", e, 40)
    p = base+3*64
    table, = unpack_from("<Q", e, p+24)
    for pos, fmt, val in [
        (p+44, "I", 0), (p+44, "I", 1), (p+44, "I", 5), (table, "I", 10),
        (table+21, "B", 255), (table+28, "B", 2), (table+30, "H", 0),
        (table+48, "I", 0), (table+48, "I", 0xffffffff), (table+52, "B", 0x42),
        (table+52, "B", 0x2f), (table+53, "B", 3), (table+54, "H", 7),
        (table+54, "H", 0xffff), (table+76, "B", 3),
    ]:
        reject(change(e, pos, fmt, val), "dump")
    for obj in (c[:-1], e[:-1], c[:17], e[:17], c[:-1]+b"!", b""):
        reject(obj, "dump")

    for text, pairs in [
        (t, [(b".coffsym 00000000", b".coffsym 00000001"), (b".coffsym", b".elfsym"),
             (b" STATIC ", b" STATICS "), (b" FUNCTION ", b" KIND "), (b"=beta", b"="),
             (b"=beta", b"=0123456789"), (b"=beta", b"@123"), (b"=beta", b"#beta"),
             (b"@00000005", b"@00000004"), (b"# suffix_name", b"# wrong_name"),
             (b"\\x7f", b"\\x7e"), (b".auxsect ", b".auxsect  "), (b".auxfunc", b".auxweak"),
             (b"ASSOCIATIVE", b"NO_COMDAT"), (b".auxweak", b".auxsect"),
             (b".auxfile1", b".auxfile2"), (b".auxfile2", b".auxfile1"),
             (b".auxfile3", b".auxfile0"), (b"=input.c", b"=input.c   ")]),
        (u, [(b".elfsym", b".coffsym"), (b" LOCAL ", b" GLOBAL "),
             (b" NOTYPE ", b" UNKNOWN "), (b" HIDDEN ", b" PROTECTED "),
             (b" WEAK ", b" WEA "), (b"<null>", b"<none>"), (b"# lpha", b"# alpha"),
             (b"8000000000000027", b"800000000000027"),
             (b"0000010000000013", b"000001000000001G")])
    ]:
        for a, b in pairs + [(b".typed64", b".reloc64"), (b"\t.end\n", b"\t.end \n")]:
            require(a in text, a)
            reject(text.replace(a, b, 1), "build")
        for k in [1, 8, 17, 25, 34, 41, 49, 56, 64, 77, 84]:
            line = text.index(b"sym ")
            reject(text[:line+k]+b"\n", "build")
    # A valid edit has to affect the bytes via a field, without a .hex override.
    modified = e.replace(pack("<Q", 2**63+39), pack("<Q", 2**63+40), 1)
    updated, _ = accepted(modified)
    require(updated == u.replace(b"8000000000000027", b"8000000000000028", 1), "edit")
    run("check", root/"case 1.o", root/"case 9.s", rc=1)
    totals["different_object"] += 1
    for args in [(), ("dump",), ("build", "a"), ("info", "a", "b"),
                 ("check", "a", "b", "c"), ("--help", "a"), ("--bad",)]:
        run(*args, rc=2)
        totals["usage"] += 1
    return dict(totals)


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("tool", type=Path)
    opts = ap.parse_args()
    with TemporaryDirectory() as folder:
        counts = exercise(opts.tool.resolve(strict=True), Path(folder))
    print("PASS symbol cases", counts)
