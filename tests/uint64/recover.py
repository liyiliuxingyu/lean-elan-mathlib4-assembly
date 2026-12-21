#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the two inverse assembly emitters on freshly generated local objects."""
from pathlib import Path
import subprocess
import sys
import tempfile


READ = "--disassemble-u64-o"
LEAN = Path(sys.argv[1]).resolve(strict=True)


def invoke(*args, data=b"", status=0):
    proc = subprocess.run([str(LEAN), *map(str, args)], input=data, capture_output=True, timeout=60)
    if proc.returncode != status or (status and (proc.stdout or not proc.stderr)):
        raise AssertionError((args, status, proc.returncode, proc.stdout[:100], proc.stderr[:200]))
    if status == 1 and proc.stderr.strip() != b"lean: unsupported or malformed native UInt64 object":
        raise AssertionError(proc.stderr[:100])
    return proc.stdout


def verify(source):
    obj = invoke("--compile-u64-o", "-", "-", data=source)
    asm = invoke("--compile-u64", "-", data=source)
    if not asm or invoke(READ, "-", data=obj) != asm:
        raise AssertionError(source[:200])
    return obj


def field(buf, offset, width=4):
    return int.from_bytes(buf[offset:offset + width], "little")


def replace(buf, offset, value):
    return buf[:offset] + value + buf[offset + len(value):]


def check():
    invoke(READ, status=2)
    invoke(READ, "-", "-", status=2)
    with tempfile.TemporaryDirectory() as tmp:
        invoke(READ, Path(tmp) / "missing.o", status=2)
    source = (b"def before (x y : UInt64) : UInt64 := if x == y then y else x + 1\n"
              b"def lastValue (a b c d e f : UInt64) : UInt64 := before a (before e f)\n")
    obj = verify(source)
    wide = verify(("def slots (x : UInt64) : UInt64 := " +
                   "".join(f"let y{i} := x + {i}; " for i in range(28)) + "y27\n").encode())
    verify(b"def nested (x y : UInt64) : UInt64 := if x == y then "
           b"(if x < 3 then x else y) else (if x > 4 then y else (if y == 0 then 1 else x))\n")
    # Exercise both directions of the search for already-decoded functions.
    funcs = "".join(f"def f{i} (x : UInt64) : UInt64 := x + {i}\n" for i in range(257))
    verify((funcs + "def f (x : UInt64) : UInt64 := f128 (f256 (f0 (f222 (f4 x))))\n").encode())

    windows = obj[:2] == b"\x64\x86"
    if windows:
        start = 140
        tail = start + field(obj, 36)
        end = start + field(obj, tail + 16)
        entry = start + field(obj, tail + 12)
        offsets = [0, 2, 4, 8, 12, 20, 36, 40, 56, 60, 80, 120, 124, 132,
                   tail, tail + 1, tail + 12, tail + 16, tail + 24, tail + 32,
                   tail + 40, tail + 54, tail + 98, tail + 108, entry, end - 1]
        if end < tail:
            offsets.append(end)
        kind = "COFF"
    else:
        if obj[:4] != b"\x7fELF":
            raise AssertionError(obj[:10])
        start = field(obj, 152, 8)
        end = len(obj)
        symbols = field(obj, 216, 8)
        entry = start + field(obj, symbols + 32, 8)
        offsets = [0, 4, 5, 6, 16, 18, 40, 52, 60, 64, 128, 136, 152, 160, 216,
                   symbols, symbols + 28, symbols + 32, symbols + 39, symbols + 40,
                   start - 1, entry, end - 1]
        kind = "ELF64"

    # A valid change to a literal must actually change the recovered text.
    imm = obj.index(b"\x48\xb8" + (1).to_bytes(8, "little") + b"\x50", start, end)
    other = source.replace(b"x + 1\n", b"x + 65537\n")
    if replace(obj, imm + 2, (65537).to_bytes(8, "little")) != verify(other):
        raise AssertionError("unexpected bytes outside the literal")

    slot = obj.index(b"\xff\x75\xf8", start, end)
    wide_slot = wide.index(b"\xff\xb5", start)
    branch = obj.index(b"\x0f\x85", start, end)
    jump = obj.index(b"\xe9", branch + 6, end)
    call = obj.index(b"\xe8", imm + 11, end)
    offsets += [start, start + 1, slot, slot + 1, slot + 2, imm, imm + 1, imm + 10,
                branch, branch + 2, jump, jump + 1, call, call + 1, len(obj) - 1]
    bad = [replace(obj, i, bytes([obj[i] ^ 1])) for i in offsets]
    bad.extend(obj[:i] for i in (0, 1, 22, start - 1, start, slot, jump + 2, end - 1, len(obj) - 1))
    bad.extend([obj + b"\0", b"not an object", b"\0" * (4 * 1024 * 1024 + 4096)])
    bad.extend(replace(obj, slot + 2, bytes([value])) for value in (0, 8, 0x80, 0xe8))
    bad.extend(replace(wide, wide_slot + 2, value.to_bytes(4, "little", signed=True))
               for value in (-128, -129, -1024, -(1 << 31), 0))
    for offset in (branch + 2, jump + 1, call + 1):
        bad.extend(replace(obj, offset, value.to_bytes(4, "little", signed=True))
                   for value in (-1, 0, (1 << 31) - 1))
    for number, sample in enumerate(bad):
        try:
            invoke(READ, "-", data=sample, status=1)
        except AssertionError as exc:
            raise AssertionError((kind, number, len(sample))) from exc
    print(f"{kind} recovery: 5 byte-identical sources, {len(bad)} malformed objects, 3 I/O or usage errors")


if __name__ == "__main__":
    check()
