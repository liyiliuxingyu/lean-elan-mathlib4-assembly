#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise the linked program independently of the compiler and linker."""
import argparse
from pathlib import Path
import os
import subprocess

from build_shelf import require, inventory, IDLE, types, SUFFIX, digest
from shelf_control import cases

C_HASH = "931efcc47222786615765ffbb7c07e187360e2fa34e2bf0c7f66866edbdb84a0"
INPUT_HASH = "8adbc9d3f57ea00540503c5f5988c6aa776639a9a2c43fcc8f86fe6115d362d0"
GOLD_HASH = "5fe534d2d903b3e3b2a80b8674ffaa0450b9cb112b2b51715f32bcaeeffa5b67"


def invoke(folder, program, args, code=0):
    r = subprocess.run([program, *args], cwd=folder, stdin=subprocess.DEVNULL,
                       timeout=120, capture_output=True)
    require(r.returncode == code and bool(r.stderr) == bool(code) and bool(r.stdout) != bool(code),
            args[:5], r.returncode, r.stdout[:90], r.stderr[:90])
    return r.stdout


def check(folder, ref):
    exe = folder/("Lean216"+SUFFIX)
    test = folder/"Checks"
    test.mkdir()
    rows = inventory()
    for i, row in enumerate(rows):
        row.update(id=i)
    data, answers = (ref/"Inputs.txt").read_bytes(), (ref/"Golden.txt").read_bytes()
    require(data == cases(rows) and digest(data) == INPUT_HASH and digest(answers) == GOLD_HASH, "control")
    require(digest((ref/"Control.c").read_bytes()) == C_HASH, "C control source")

    def cli(*args, code=0):
        return invoke(test, exe, args, code)

    require(cli("--test").startswith(b"PASS - 212"), "examples")
    require(cli("--batch", ref/"Inputs.txt") == answers, "C results")
    require(cli("--batch", folder/"Examples.txt") == (folder/"Expected.txt").read_bytes(), "examples")
    lines = cli("--list").splitlines(keepends=True)
    require(len(lines) == 216 and b"".join(lines) == (folder/"Index.txt").read_bytes(), "list")
    for word in (b"mathlib", b"lINTER", b"Batteries", b"UINT32", b"jsx", b"204", b"Xor3"):
        expected = b"".join(l for l in lines if word.lower() in l.lower())
        require(cli("--list", word.decode()) == expected, word)
    requests = data.decode().splitlines()[:212]
    values = answers.splitlines(keepends=True)[:212]
    examples = [(r[0], r[1:], v) for r, v in zip((l.split() for l in requests), values)]
    by_id = {int(i): (p, v) for i, p, v in examples}
    for i, row in enumerate(rows):
        name = row["name"]
        fields = lines[i].decode().split()
        require(fields[:4] == [f"{i:03}", row["module"], name, row["signature"]], i)
        text = cli("--info", f"{i:03}")
        require(text.startswith(lines[i]) and row["file_sha256"].encode() in text, i)
        if i in IDLE:
            cli(name, code=8 if i == 3 else 9)
            require(b"Example " not in text, i)
        else:
            p, v = by_id[i]
            require(cli(name, *p) == v and f"Records/G{i:03}.s".encode() in text, i)
    print("PASS - 216 fixed IDs, 216 names, 7 filters, 212 examples and 16324 original C results")

    cli("--list", "NothingMatchesThisASCII", code=10)
    cli("--batch", test/"no-such-file", code=3)
    cli("--info", "216", code=4)
    cli("--help", "x", code=2)
    cli(code=2)
    for arg in ["", "001a", "216", "4294967296", "-1", "+20", "1.5", "not-a-name",
                "1"*256, chr(0x4e00), "--", "lp_mathlib_Bool_xor"]:
        cli(arg, code=4)
    for arg in ("256", "-1", "1 ", " 1", "12x", "+1", "0x1", "18446744073709551616", ""):
        cli("68", arg, "0", code=4)
    cli("68", "0", code=4)
    cli("68", "0", "0", "1", code=4)
    cli("205", "4294967296", "255", code=4)
    cli("204", "18446744073709551616", "255", code=4)
    require(cli("204", "18446744073709551615", "255") == b"255\n", "UInt64 maximum")
    require(cli("204", "9223372036854775808", "255") == b"62\n", "UInt8 wrap")
    require(cli("205", "2147483648", "0") == b"31\n", "UInt32 high bit")
    for i in ("204", "205"):
        cli(i, "000", "99", code=7)
    for i, (bad, code) in enumerate([(b"", 4), (b"  \t\n", 4), (b"68 0 1\r", 4),
                                     (b"68 0 1\r 2", 4), (b"68 1\0 1", 4), (b"\x80", 4),
                                     (b"\xef\xbb", 4), (b"100 0 0 0\n68 2\n", 4),
                                     (b"68 1 0\n204 0 3\n", 7), (b"68 1 0\n3\n", 8),
                                     (b"0 2 1\n55 1 0", 9), (b"68 1 1 1 1\n", 4),
                                     (b" "*1048577, 5), (b"68 1 1\n"*16385, 5)]):
        path = test/f"bad{i}.txt"
        path.write_bytes(bad)
        cli("--batch", path, code=code)
    path = test/"two words.txt"
    path.write_bytes(b"\xef\xbb\xbf \tlp_mathlib_Bool_xor3\t1  0 1 \r\n\n068 1 0")
    require(cli("--batch", path) == b"0\n0\n", "tokenization")
    path = test/"calls.txt"
    path.write_bytes(b"68 1 1\n"*16384)
    require(cli("--batch", path) == b"1\n"*16384, "maximum batch")
    path = test/"size.txt"
    path.write_bytes(b"68 1 1".ljust(1048576, b" "))
    require(cli("--batch", path) == b"1\n", "maximum size")
    print("PASS - width and overflow checks, batch limits, no partial output and nonzero guards")


def linker(folder):
    link = folder/("lean-link-library"+SUFFIX)
    keys = [f"G{i:03}" for i in range(216) if i not in IDLE]
    entry = (folder/"Entry.o").read_bytes()
    if os.name == "posix":
        # Outside the two permitted branch opcodes, a PLT32 relocation must fail.
        from struct import unpack_from
        table = unpack_from("<Q", entry, 40)[0]
        n = unpack_from("<H", entry, 60)[0]
        sections = [unpack_from("<IIQQQQIIQQ", entry, table+i*64) for i in range(n)]
        rela, = [s for s in sections if s[1] == 4]
        base = sections[rela[7]][4]
        loc = next(unpack_from("<Q", entry, a)[0] for a in range(rela[4], rela[4]+rela[5], 24)
                   if unpack_from("<I", entry, a+8)[0] == 4)
        bad = bytearray(entry)
        require(bad[base+loc-1] == 0xe9, "jmp")
        bad[base+loc-1] = 0x90
        (folder/"Invalid.o").write_bytes(bad)

    def attempt(name, labels, driver="Entry.o", code=False, okay=False):
        target = folder/(name+SUFFIX)
        operands = []
        for j, k in enumerate(labels):
            elem = [k, keys[j%len(keys)]+".o"]
            operands.extend(["--group", *elem, "--end"] if SUFFIX else elem)
        args = (["--entry", "win_start"] if SUFFIX else [])+[target, driver, *operands]
        r = subprocess.run([link, *args], cwd=folder, capture_output=True, timeout=120)
        require((r.returncode == 0) == okay and target.exists() == (okay or code),
                name, r.returncode, r.stderr[:80])
        return target
    attempt("Short", keys[:-1])
    attempt("Duplicate", keys[:-1]+[keys[0]])
    attempt("TooMany", keys+["A"+str(i) for i in range(45)])
    if not SUFFIX:
        attempt("Opcode", keys, "Invalid.o")
    original = attempt("Again", keys, okay=True)
    attempt("Again", keys, code=True)
    require(original.read_bytes() == (folder/("Lean216"+SUFFIX)).read_bytes(), "existing file changed")
    swapped = list(keys)
    i, j = swapped.index("G168"), swapped.index("G215")
    swapped[i], swapped[j] = swapped[j], swapped[i]
    wrong = attempt("Swapped", swapped, okay=True)
    invoke(folder, wrong, ["--test"], 6)
    print("PASS - incomplete, duplicate, excess and exchanged groups, no overwrite")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--units", type=Path, required=True)
    p.add_argument("--control", type=Path, required=True)
    a = p.parse_args()
    check(a.units.resolve(), a.control.resolve())
    linker(a.units.resolve())
