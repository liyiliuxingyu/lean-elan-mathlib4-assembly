#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Only run programs generated here from fixed, known UInt64 expressions."""
from argparse import ArgumentParser
import os
from pathlib import Path
from struct import unpack_from
import subprocess
import sys
import tempfile

COMPILE = "--compile-u64-exe"
LINK = "--link-u64-o"
WINDOWS = os.name == "nt"
MAX = (1 << 64) - 1


def check(value, *details):
    if not value:
        raise AssertionError(details)


def pe_image(data, obj):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "windows"))
    from audit import inspect
    kind, imports = inspect(data)
    check(kind == "console" and imports == {
        "kernel32.dll": {"GetCommandLineW", "GetStdHandle", "WriteFile", "LocalFree", "ExitProcess"},
        "shell32.dll": {"CommandLineToArgvW"}}, imports)
    pe = unpack_from("<I", data, 60)[0]
    opt = pe + 24
    check(unpack_from("<H", data, pe+6)[0] == 4)
    check(unpack_from("<I", data, opt+16)[0] == 0x4000)
    check(unpack_from("<II", data, opt+112+8*3) == (0x2000, 24))
    check(unpack_from("<II", data, opt+112+8*5) == (0x3000, 12))
    for index, (name, flags) in enumerate([(b".rdata", 0x40000040), (b".pdata", 0x40000040),
                                           (b".reloc", 0x42000040), (b".text", 0x60000020)]):
        off = opt + 240 + 40*index
        check(data[off:off+8].rstrip(b"\0") == name, name)
        check(unpack_from("<I", data, off+36)[0] == flags, name)
        check(unpack_from("<III", data, off+12) ==
              (4096*(index+1), 512 if index != 3 else len(data)-2048, 512*(index+1)))
    tail = 140 + unpack_from("<I", obj, 36)[0]
    entry, size = unpack_from("<II", obj, tail+12)
    check(unpack_from("<I", data, opt+56)[0] == (0x4800 + size + 4095) & ~4095)
    check(len(data) == 4096 + ((size+511) & ~511))
    check(not any(data[4096+size:]))
    # Verify the relocation refers to the pointer used to invoke the Win64 wrapper.
    page, length, fixup, pad = unpack_from("<IIHH", data, 0x600)
    check((page, length, fixup >> 12, pad) == (0x1000, 12, 10, 0))
    base = unpack_from("<Q", data, opt+24)[0]
    check(unpack_from("<Q", data, 512+(fixup & 4095))[0] == base+0x4800+entry)
    begin, end, info, wrapper, limit, unwind = unpack_from("<6I", data, 0x400)
    check(begin == 0x4000 < end <= 0x4800 and wrapper == 0x4800+entry and limit == 0x4800+size)
    check(data[info-0xe00:info-0xe00+8] == bytes((1, 7, 2, 0, 7, 1, 21, 0)))
    check(data[unwind-0xe00:unwind-0xe00+12] == obj[tail:tail+12])
    return 140, size


def elf_image(data, obj):
    check(data[:7] == b"\x7fELF\2\1\1" and unpack_from("<HHIQQ", data, 16) == (3, 62, 1, 176, 64))
    check(unpack_from("<HHH", data, 52) == (64, 56, 2))
    check(unpack_from("<II6Q", data, 64) == (1, 5, 0, 0, 0, len(data), len(data), 4096))
    check(unpack_from("<II6Q", data, 120) == (0x6474e551, 6, 0, 0, 0, 0, 0, 16))
    start, size = unpack_from("<QQ", obj, 152)
    check(len(data) == 4096 + size and len(obj) == start + size)
    return start, size


def test(lean, root):
    env = dict(os.environ, PATH="", LEAN_PATH="", ELAN_HOME=str(root / "unused"))

    def run(*args, status=0, data=b"", out=b""):
        p = subprocess.run([str(x) for x in args], input=data, cwd=root, env=env,
                           capture_output=True, timeout=60)
        check(p.returncode == status and (out is None or p.stdout == out)
              and bool(p.stderr) == bool(status), args, p.returncode, p.stdout[:100], p.stderr[:200])
        return p.stderr if status else p.stdout

    def generate(tag, text):
        src = root / (tag + ".lean")
        obj = root / (tag + ".o")
        exe = root / (tag + ".exe")
        linked = root / (tag + "-linked.exe")
        src.write_bytes(text.encode())
        run(lean, COMPILE, src, exe)
        run(lean, "--compile-u64-o", src, obj)
        raw = obj.read_bytes()
        listing = run(lean, "--compile-u64", src, out=None)
        run(lean, "--disassemble-u64-o", obj, out=listing)
        run(lean, "--assemble-u64", "-", "-", data=listing, out=raw)
        run(lean, LINK, obj, linked)
        data = exe.read_bytes()
        check(data == linked.read_bytes() and raw == obj.read_bytes() and src.read_bytes() == text.encode())
        start, size = (pe_image if WINDOWS else elf_image)(data, raw)
        check(data[4096:4096+size] == raw[start:start+size])
        check(os.access(exe, os.X_OK) and os.access(linked, os.X_OK))
        return exe, linked, raw, start

    values = (2, 3, 5, 7, 11, 13)
    for count in range(7):
        names = "abcdef"[:count]
        params = f"({' '.join(names)} : UInt64) " if count else ""
        expr = " + ".join(f"{n}*{v}" for n, v in enumerate(names, 1)) or str(MAX)
        source = f"def weighted {params}: UInt64 := {expr}\n"
        prog, linked, raw, start = generate(f"计算 {count} ! &", source)
        args = values[:count]
        result = sum(n*v for n, v in enumerate(args, 1)) if count else MAX
        run(prog, *args, out=f"{result}\n".encode())
        run(linked, *args, out=f"{result}\n".encode())
        err = run(prog, *args, 0, status=2)
        check(err == f"expected {count} decimal UInt64 arguments\n".encode(), err)

    text = ("def delta (a b : UInt64) : UInt64 := if a < b then b-a else a-b\n"
            "def result (x y : UInt64) : UInt64 := let z := delta x y; "
            "if x == y then x+1 else ((z / y) + x % y) ^^^ (x <<< y)\n")
    prog, linked, raw, start = generate("嵌套", text)
    for x, y in [(0, 0), (1, 0), (MAX, 0), (MAX, 1), (0, MAX), (MAX, MAX), (MAX, 65),
                 (2, 3), (7, 2), (64, 128), (1 << 63, 64), (33, (1 << 63)+1)]:
        total = abs(x-y) // y + x % y if y else x
        value = (x+1 if x == y else total ^ (x << (y % 64))) & MAX
        run(linked, "00"+str(x), y, out=f"{value}\n".encode())
    for args in [(), (1,), ("", 0), ("-1", 2), ("+1", 2), (" 1", 2), ("1 ", 2), ("0x1", 0),
                 ("０", 2), (1, MAX+1), (1, "9"*120), (1, "1\t2"), ("0.5", 1), (3, 1, 2)]:
        run(prog, *args, status=2)

    # Many functions cross page boundaries in both the object and the image.
    series = "".join(f"def f{i} (x : UInt64) : UInt64 := x + {i}\n" for i in range(300))
    large, _, _, _ = generate("many", series + "def g (x : UInt64) : UInt64 := f123 (f298 x)\n")
    run(large, MAX, out=b"420\n")
    for flag, payload in ((COMPILE, text.encode()), (LINK, raw)):
        target = root / (flag + ".exe")
        run(lean, flag, "-", target, data=payload)
        run(lean, flag, "-", target, data=payload, status=2)
        check(target.read_bytes() == prog.read_bytes())
        run(lean, flag, "-", "-", data=payload, out=prog.read_bytes())
        run(lean, flag, "-", data=payload, status=2)
        run(lean, flag, "absent", root/"unwritten", status=2)
    bad = root / "unwritten"
    for invalid in [b"", raw[:start], raw[:-1], raw+b"\0", b"\0"+raw[1:],
                    raw[:start]+b"\x90"+raw[start+1:], prog.read_bytes()]:
        run(lean, LINK, "-", bad, data=invalid, status=1)
        run(lean, LINK, "-", "-", data=invalid, status=1)
        check(not bad.exists())
    run(lean, COMPILE, "-", bad, data=b"def f : UInt64 := missing\n", status=1)
    check(not bad.exists() and not (root/"-").exists() and not (root/"unused").exists())
    print(f"{'PE32+' if WINDOWS else 'ELF64'} UInt64 programs: 9 identical image pairs, "
          "0-6 arguments, numeric limits, file and pipe inputs, invalid data and no overwrite passed")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("lean", type=Path)
    parser.add_argument("--scratch", type=Path)
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=options.scratch) as directory:
        test(options.lean.resolve(strict=True), Path(directory).resolve())
