#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Offline functional tests for the two object layouts and the CLI."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack
import subprocess


def require(ok, *why):
    if not ok:
        raise ValueError(why)


def coff(name, code):
    # One AMD64 external, long section name, possible inline symbol name.
    strings = b".text$"+name+b"\0"
    label = name.ljust(8, b"\0") if len(name) <= 8 else pack("<II", 0, 10)
    h = pack("<HHIIIHH", 0x8664, 1, 0, 60+len(code), 1, 0, 0)
    t = pack("<8sIIIIIIHHI", b"/4", 0, 0, len(code), 60, 0, 0, 0, 0, 0x60501020)
    symbol = pack("<8sIhHBB", label, 0, 1, 32, 2, 0)
    return h+t+code+symbol+pack("<I", len(strings)+4)+strings, b"COFF", 1, 0, 60


def elf(name, code):
    strings = b"\0.text."+name+b"\0.strtab\0.symtab\0"
    snames = strings.index(b".strtab")
    names = 64+len(code)
    syms = (names+len(strings)+7)//8*8
    symbols = bytes(24)+pack("<IBBHQQ", 7, 0x12, 0, 2, 0, len(code))
    pos = syms + len(symbols)
    h = pack("<16sHHIQQQIHHHHHH", b"\x7fELF\x02\x01\x01", 1, 62, 1, 0, 0, pos, 0,
             64, 0, 0, 64, 4, 1)
    sec = "<IIQQQQIIQQ"
    sections = [bytes(64), pack(sec, snames, 3, 0, 0, names, len(strings), 0, 0, 1, 0),
                pack(sec, 1, 1, 6, 0, 64, len(code), 0, 0, 16, 0),
                pack(sec, snames+8, 2, 0, 0, syms, len(symbols), 1, 1, 8, 24)]
    image = (h+code+strings).ljust(syms, b"\0")+symbols+b"".join(sections)
    return image, b"ELF64", 2, 1, 64


def call(tool, root, args, expected):
    p = subprocess.run([tool, *args], cwd=root, capture_output=True,
                       stdin=subprocess.DEVNULL, timeout=180)
    require(p.returncode == expected, str(args)[:90], p.returncode, expected, p.stderr[:80])
    if expected == 0:
        require(not p.stderr and p.stdout, args)
        return p.stdout
    require(p.stderr and not p.stdout, "incomplete error or partial output", str(args)[:70])


def verify(tool, root):
    base = root/"目标 文件.o"
    count = refused = 0
    require(b"lean-span" in call(tool, root, ["--help"], 0), "help")
    for args in ([], ["--help", "x"], ["--table"], ["--show", "x"], ["--find", "", "x"],
                 ["--find", "α", "x"], ["bad", "x"], ["--show", "x"*4096, "x"]):
        call(tool, root, args, 2)
    call(tool, root, ["--table", root/"none.o"], 3)
    base.write_bytes(bytes(8*1024*1024+1))
    call(tool, root, ["--table", base], 5)
    # The payload is opaque data. No part of an input is executed.
    for build in (coff, elf):
        for name in (b"x1a", b"main", b"run_main", b"Func_1234", b"lp_mathlib_Bool_xor3", b"q"*4095):
            for size in (1, 15, 16, 17, 55, 56, 63, 64, 65, 257):
                code = bytes(i & 255 for i in range(size))
                raw, kind, sec, idx, off = build(name, code)
                base.write_bytes(raw)
                record = b"%s\t%s\t%d\t%d\t%d\t%d\t0\t%s\n" % (
                    kind, name, sec, idx, off, size, sha256(code).hexdigest().encode())
                header = b"format\tsymbol\tsection\tsymbol_index\tfile_offset\tcode_bytes\trelocations\tsha256\n"
                table = header+record
                detail = "".join(f"{off+i:08x} {code[i:i+16].hex(' ')}\n"
                                 for i in range(0, len(code), 16)).encode()
                for args, answer in ((["--table"], table), (["--find", name[-3:].decode()], table),
                                     (["--show", name.decode()], table+detail)):
                    require(call(tool, root, [*args, base], 0) == answer, kind, size, args[0])
                require(base.read_bytes() == raw, "object changed")
                count += 1
        for mode in ("--find", "--show"):
            call(tool, root, [mode, "Missing", base], 1)
        normal, *unused = build(b"l_test_function", b"\x90\xc3")
        for broken in (b"", normal[:63], normal[:-1], normal+b"!", b"?" + normal[1:],
                       build(b"9bad_name", b"\xc3")[0], build(b"invalid-name", b"\xc3")[0],
                       build(b"Name", b"")[0], normal.replace(b".text", b".data", 1)):
            base.write_bytes(broken)
            call(tool, root, ["--table", base], 4)
            refused += 1
        base.write_bytes(build(b"x"*4096, b"\xc3")[0])
        call(tool, root, ["--table", base], 5)
    print(f"PASS - {count} range fixtures in three modes, {refused} invalid inputs,"
          " three limits, four misses, eight usage errors and one missing file")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir()
    verify(args.tool.resolve(strict=True), args.out.resolve(strict=True))
