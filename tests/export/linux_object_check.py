#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise actual ELF output, no-overwrite behavior and invalid inputs."""
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "linux"))
from elf_fixture import sample, SOURCE


def run(exe, *args, status=0):
    proc = subprocess.run([exe, *args], capture_output=True, stdin=subprocess.DEVNULL,
                          env={"PATH": "/nonexistent"}, timeout=30)
    if proc.returncode != status:
        raise AssertionError((args, status, proc.returncode, proc.stdout[:100], proc.stderr[:200]))
    return proc.stdout


def check(cond):
    if not cond:
        raise AssertionError("unexpected ELF recovery")


def verify(exe, folder):
    raw = sample()
    obj = folder / "输入 例子.o"
    src = folder / "还原 1.s"
    obj.write_bytes(raw)
    check(b"Usage" in run(exe, "--help"))
    run(exe, status=1)
    run(exe, obj, status=1)
    check(run(exe, obj, "-") == SOURCE)
    run(exe, obj, src)
    check(src.read_bytes() == SOURCE and obj.read_bytes() == raw)
    src.write_bytes(b"leave this alone")
    run(exe, obj, src, status=1)
    run(exe, obj, obj, status=1)
    check(src.read_bytes() == b"leave this alone" and obj.read_bytes() == raw)
    missing = folder / "missing"
    run(exe, missing, "-", status=1)
    run(exe, folder, "-", status=1)
    # Header and symbol ranges, unknown opcode, truncated tail, branch into an
    # instruction, explicit addends, RELA type, symbol indices and ULEB128.
    cases = [raw[:n] for n in (0, 1, 62, 63, 64, 90, 103, 247, 248, 295, 296, 398, 400, 975)]
    for at, value in [
        (0, b"\x00"), (4, b"\x01"), (5, b"\x02"), (16, b"\x02"), (18, b"\x03"),
        (40, b"\xff"*8), (60, b"\xff\xff"), (62, b"\x02"), (64, b"\x0f\x0b"),
        (68, b"\x01"), (68, b"\x7f"), (72, b"\x01"), (90, b"\x48"), (128, b"\xff"*4),
        (180, b"\x08"), (182, b"\xff\xff"), (184, b"\xff"*8), (248, b"\xff"*8),
        (256, b"\x01"), (260, b"\xff"*4), (272, b"\x08"), (296, b"\x80"), (398, b"x"),
        (400+64*3+24, b"\xff"*8), (400+64*4+44, b"\xff"*4), (400+64*8+56, b"\x01"),
    ]:
        cases.append(raw[:at] + value + raw[at+len(value):])
    for i, data in enumerate(cases):
        obj.write_bytes(data)
        if run(exe, obj, missing, status=1) or missing.exists() or obj.read_bytes() != data:
            raise AssertionError(("changed input or left output", i))
    print(f"ELF recovery: exact source, Unicode, stream, no overwrite and {len(cases)} invalid objects passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        verify(Path(sys.argv[1]).resolve(strict=True), Path(temp))
