#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify the original COFF call sites before linking a Windows reference program."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
import subprocess

HERE = Path(__file__).resolve().parent
TARGET = "lp_mathlib_instDecidableEqSignType"
CALLS = tuple("lp_mathlib_List_signVariations___redArg___lam__"+i for i in "01")
PINS = ("a3662756f7af0a8b6e9274952faf2dff34b0f50a4daeb641d9ae95b2f0ddf634",
        "36bc3b63fd0f3ec01c2e7368114d42ae9b92a0fefc995e2c71f1a61433a42b9d")


def check(condition, *detail):
    if not condition:
        raise ValueError(detail)


def section(data, name):
    """Return code, validated relocations and the file offset for a negative test."""
    machine, n, _, ptr, symbols, extra = unpack_from("<HHIIIH", data)
    check(machine == 0x8664 and not extra, name, "expected AMD64 COFF")
    strings = ptr + symbols*18
    size, = unpack_from("<I", data, strings)
    check(strings+size <= len(data), "truncated strings")

    def string(index):
        check(4 <= index < size, "string offset", index)
        return data[strings+index:data.index(b"\0", strings+index, strings+size)].decode("ascii")

    matched = []
    for i in range(n):
        header = 20 + i*40
        stem = data[header:header+8].rstrip(b"\0")
        tag = string(int(stem[1:])) if stem.startswith(b"/") else stem.decode("ascii")
        if tag == ".text$"+name:
            matched.append(header)
    check(len(matched) == 1, name, "missing or duplicate function")
    header, = matched
    nbytes, off, rel, _, count = unpack_from("<IIIIH", data, header+16)
    check(0 < nbytes <= len(data)-off, "bad code length")
    raw = data[off:off+nbytes]
    check(count == (0 if name == TARGET else 1), name, "relocation count")
    records = []
    for i in range(count):
        near, index, kind = unpack_from("<IIH", data, rel+10*i)
        check(0 < near <= len(raw)-4 and index < symbols, "offset or symbol index")
        check(kind == 4 and raw[near-1:near+4] == b"\xe8\0\0\0\0", name, "expected call rel32")
        start = ptr + index*18
        zero, value, offset, sec, _, storage, _ = unpack_from("<IIIhHBB", data, start)
        check(zero == 0 and sec == 0 and offset == 0 and storage == 2, name, "not external")
        symbol = string(value)
        check(symbol == TARGET, name, "wrong relocation target", symbol)
        records.append((near, kind, symbol))
    return raw, records, rel


def validate(before, after, name):
    raw, records, pos = section(before, name)
    code, targets, _ = section(after, name)
    check(code == raw and targets == records, name, "code or reference changed")
    if records:
        # Leave the call and relocation count intact, changing only the
        # referenced symbol index. Reject before attempting execution.
        wrong = bytearray(before)
        wrong[pos+4:pos+8] = bytes(4)
        try:
            section(wrong, name)
        except ValueError:
            pass
        else:
            raise ValueError("accepted changed relocation")
    print(name, len(raw), "code bytes", records)


def reference(a):
    root = a.out.resolve()
    root.mkdir()
    def run(*args):
        p = subprocess.run(args, cwd=root, stdin=subprocess.DEVNULL, capture_output=True, timeout=150)
        check(p.returncode == 0, args[0], p.returncode, p.stderr[:380])
        return p.stdout

    parts = []
    for i, (file, names) in enumerate(((a.caller, CALLS), (a.provider, (TARGET,)))):
        before = file.read_bytes()
        check(sha256(before).hexdigest() == PINS[i], file)
        out = root/f"part{i}.o"
        selected = ["--only-section=."+k+"$"+name for name in names for k in ("text", "xdata", "pdata")]
        run(a.objcopy, *selected, "--strip-unneeded", file.resolve(), out)
        for name in names:
            validate(before, out.read_bytes(), name)
        parts.append(out)
    run(a.assembler, "--64", "--defsym", "WIN64=1", "-o", "Reference.o", HERE/"Reference.s")
    lib = a.lib.resolve()
    exe = root/"Reference.exe"
    run(a.linker, "-m", "i386pep", "--entry", "win_start", "--gc-sections", "--exclude-all-symbols",
        "-s", "--no-insert-timestamp", "--subsystem", "console", "-o", exe, a.entry.resolve(), "Reference.o",
        *parts, lib/"libkernel32.a", lib/"libshell32.a")
    want = a.expected.read_bytes()
    check(sha256(want).hexdigest() == "12b0e4ada3c6a57070412adc1887f63bbb5c64f266fd5d60fe64369a2ecc9f74",
          "different oracle")
    check(run(exe, "--all") == want == run(a.program.resolve(), "--all"), "mismatch")
    print("PASS - 2 external call sites, 2 wrong indices refused, 6561 Windows reference results")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--objcopy", default="llvm-objcopy")
    p.add_argument("--linker", default="ld.lld")
    p.add_argument("--assembler", default="as")
    for flag in ("lib", "caller", "provider", "entry", "program", "expected", "out"):
        p.add_argument("--"+flag, type=Path, required=True)
    reference(p.parse_args())
