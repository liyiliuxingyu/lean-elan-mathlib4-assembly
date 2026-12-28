#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise hand-written UInt64 numeral parsing, object round trips and a native executable."""
import argparse
import os
from pathlib import Path
import random
import re
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
MASK = (1 << 64) - 1


def check(ok, *context):
    if not ok:
        raise ValueError(context)


def samples():
    samples = []
    gen = random.Random(93)
    for base, prefix, fmt in ((2, "0b", "b"), (8, "0o", "o"), (10, "", "d"), (16, "0x", "x")):
        values = [0, 1, base - 1, base, 255, 256, 1 << 63, MASK - 1, MASK,
                  1 << 64, (1 << 64) + 1, 1 << 128, (1 << 128) + 55]
        values.extend(gen.getrandbits(size) for size in (7, 31, 63, 64, 65, 96, 137))
        for i, n in enumerate(values):
            digits = format(n, fmt)
            samples.append((prefix + digits, n & MASK))
            digits = digits.upper() if i % 2 else digits
            groups = ("__" if i % 3 else "_").join(
                digits[j:j+3] for j in range(0, len(digits), 3))
            samples.append((prefix.upper() + ("_" if prefix else "00_") + groups, n & MASK))
    samples.extend([("0x_abCD_Ef", 11259375), ("0b__0_001", 1), ("0O0_077", 63),
                    ("010", 10), ("1_2__3", 123), ("0x0000_00B_A", 186)])
    return samples


def declared(words):
    return "".join(f"def wordSample{i} : UInt64 := {v}\n" for i, v in enumerate(words)).encode()


def oracle(lean, cases, example, folder):
    # Print each result as a decimal value using the user's official Lean.
    program = folder / "Reference.lean"
    lines = declared(word for word, _ in cases) + example
    lines += b"\ndef main : IO Unit := do\n"
    for i in range(len(cases)):
        lines += f"  IO.println wordSample{i}\n".encode()
    lines += b"  IO.println (joinBytes 18 52)\n"
    program.write_bytes(lines)
    result = subprocess.run([lean, "--run", program.name], cwd=folder,
                            input=b"", capture_output=True, timeout=3600)
    expected = [str(n).encode() for _, n in cases] + [b"4660"]
    check(not result.returncode and result.stdout.splitlines() == expected,
          result.returncode, result.stdout[:250], result.stderr[:250])
    print("Official Lean matched all", len(cases), "words and the example", flush=True)


def exercise(lean, compiler, folder, official):
    env = dict(os.environ, PATH="", LEAN_PATH="", ELAN_HOME=str(folder / "unused"))

    def run(*args, data=b"", status=0):
        result = subprocess.run(args, cwd=folder, env=env, input=data, capture_output=True, timeout=180)
        check(result.returncode == status and bool(result.stderr) == bool(status),
              args, result.returncode, result.stderr[:160], data[:100])
        check(not status or not result.stdout, "partial output", args, data[:100])
        return result.stdout

    example = (ROOT / "examples/JoinBytes.lean").read_bytes()
    cases = samples()
    if official:
        oracle(official, cases, example, folder)
    words = declared(v for v, _ in cases)
    decimal = declared(n for _, n in cases)
    direct = run(compiler, "-", data=words)
    check(direct == run(compiler, "-", data=decimal), "different assembly for decimal controls")
    values = re.findall(rb"movabs rax, 0x([0-9a-f]{16})", direct)
    check([int(s, 16) for s in values] == [n for _, n in cases], "wrong immediate")
    check(direct == run(lean, "--compile-u64", "-", data=words), "driver output")
    obj = run(lean, "--compile-u64-o", "-", "-", data=words)
    check(obj and obj == run(lean, "--compile-u64-o", "-", "-", data=decimal), "object differs")
    check(direct == run(lean, "--disassemble-u64-o", "-", data=obj), "object reader")
    check(obj == run(lean, "--assemble-u64", "-", "-", data=direct), "object writer")
    print("Matched", len(cases), "literals, both drivers, all immediates and object bytes", flush=True)

    # A single very long token may neither wrap the input cursor nor erase an earlier carry.
    huge = "0x" + ("0_" * 190000) + "A5"
    check(run(compiler, "-", data=declared([huge])) == run(compiler, "-", data=declared([165])),
          "leading zeros")
    max_value = ("0XFFFF_FFFF_FFFF_FFFF", "0b" + "1" * 64, "0o1" + "7" * 21,
                 "18_446_744_073_709_551_615")
    for value in max_value:
        source = declared([value + " - 1"])
        check(run(compiler, "-", data=source) == run(compiler, "-", data=declared([str(MASK) + " - 1"])),
              "overflow set too early", value)

    bad = ["0x", "0X__", "0x_", "0Xg", "0x_F_", "0x_ f", "0x /- -/ 1", "0_x12",
           "0x2.1", "0xaZ", "0x0x0", "0Xf_+1", "0b", "0b___", "0B_2", "0b2", "0b1002",
           "0b1_02", "0b_1_", "0b_ 0", "0o", "0O_", "0o8", "0O9", "0o17_8", "00x5",
           "0x0_/-gap-/1", "0d12", "0_0", "0_1", "0__10", "0_0_", "1_", "123___", "1_ 2", "1___x", "1_+2", "3__-1"]
    for value in ("0x1_0000_0000_0000_0000", "0B1" + "0" * 64, "0o2" + "0" * 21,
                  "18_446_744_073_709_551_616", "0xF" + "0" * 70 + "1"):
        for op in ("-", "/", "%"):
            bad.append(f"({value} : UInt64) {op} 3")
    for token in bad:
        source = declared(["0xF", token])
        run(compiler, "-", data=source, status=1)
        run(lean, "--compile-u64-o", "-", "-", data=source, status=1)
    print("Rejected", len(bad), "inputs on both routes without partial output", flush=True)

    decimal = example.replace(b"0xFF", b"255").replace(b"0b0000_1000", b"8").replace(b"0o377", b"255")
    check(example != decimal and b"0x" not in decimal and b"0b" not in decimal and b"0o" not in decimal)
    image = run(lean, "--compile-u64-exe", "-", "-", data=example)
    check(image and image == run(lean, "--compile-u64-exe", "-", "-", data=decimal), "linked image")
    exe = folder / "JoinBytes.exe"
    run(lean, "--compile-u64-exe", "-", exe, data=example)
    check(exe.read_bytes() == image)
    for hi, lo in [(18, 52), (0, 0), (0, 255), (255, 0), (255, 255), (256, 256),
                   (MASK, 1), (1, MASK), (MASK, MASK), (0x1234, 0xabcd)]:
        expected = ((hi & 255) << 8) | (lo & 255)
        check(run(exe, str(hi), str(lo)) == f"{expected}\n".encode(), hi, lo)
    run(exe, "0x12", "52", status=2)
    print("JoinBytes: ten native results, identical decimal program and decimal-only CLI passed", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lean", type=Path)
    parser.add_argument("compiler", type=Path)
    parser.add_argument("--official", type=Path)
    parser.add_argument("--scratch", type=Path)
    options = parser.parse_args()
    with TemporaryDirectory(dir=options.scratch) as temp:
        exercise(options.lean.resolve(strict=True), options.compiler.resolve(strict=True),
                 Path(temp).resolve(), options.official.resolve(strict=True) if options.official else None)
