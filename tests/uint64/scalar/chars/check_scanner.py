#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independent Unicode, file and argument tests for the linked assembly scanner."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import subprocess


def require(ok, *why):
    if not ok:
        raise ValueError(why)


def run(app, root, args, code):
    p = subprocess.run([app, *args], cwd=root, capture_output=True,
                       stdin=subprocess.DEVNULL, timeout=1200)
    require(p.returncode == code, code, p.returncode, p.stdout[-112:], p.stderr[:107])
    if code in (0, 1):
        require(p.stdout and not p.stderr, "unexpected error output")
        return p.stdout
    require(not p.stdout and p.stderr, "partial result or missing diagnostic")
    return p.stderr


def read_rows(path):
    data = path.read_bytes().replace(b"\r\n", b"\n")
    require(sha256(data).hexdigest() == "c9310e78763f822f05eb1f2897908a631faa534b69d53db9ef76233bf89409ce",
            "wrong results file")
    lines = data.splitlines()
    require(lines[-1] == b"total 1112064 1461", "metadata")
    return {int(k): int(m) for k, m in (line.split() for line in lines[:-1])}, data


def model(text, by_file, table):
    if by_file:
        text = text.removeprefix("\ufeff").replace("\r\n", "\n")
    kind = {0: "outside", 13: "whitespace", 14: "ascii", 8: "unicode"}
    line = column = 1
    outside = 0
    entries = []
    for c in text:
        mask = table.get(ord(c), 0)
        if not mask:
            outside += 1
        if (not by_file or not mask) and len(entries) < 80:
            entries.append(f"{line}:{column} U+{ord(c):04X} {kind[mask]}\n")
        if c == "\n":
            line, column = line + 1, 1
        else:
            column += 1
    tail = f"characters {len(text)}  listed {len(text)-outside}  outside {outside}  shown {len(entries)}\n"
    return int(outside > 0), ("".join(entries) + tail).encode()


def check(app, root, path, swapped):
    table, expected = read_rows(path)
    require(run(app, root, ["--all"], 0) == expected, "full Lean table")
    if swapped:
        require(b"predicate" in run(swapped, root, ["--all"], 6), "swapped columns")
    require(b"MathChars" in run(app, root, ["--help"], 0), "help")
    for args in ([], ["--unknown"], ["--all", "-"], ["--help", "extra"], ["--file"],
                 ["--text"], ["--text", "a", "b"], ["--fil", "anything"]):
        run(app, root, args, 2)
    run(app, root, ["--file", "missing.lean"], 3)
    samples = ("", " ", "\n", "\r\n", "abc\ndef", "a\rb", "\t\u00a0\x7f", "∃ α : ℕ, α = 0",
               "A+B=C", "é e\u0301 中", "\ufeffalpha\r\nβ", "\ufeff\ufeff", "😀\r\n🙃💡",
               "🙂\U00010000\U0010ffff", "\ud7ff\ue000\uffff", "\ufeff\r\n\t\r\n\n\r",
               "x🙂y" * 91, "x" * 5000, "🍒" * 256, "\u26a0\ufe0f\u26a0\ufe0e",
               "A\\\"B %PATH% !x! & | ^ :<>*")
    for i, text in enumerate(samples):
        rc, correct = model(text, False, table)
        require(run(app, root, ["--text", text], rc) == correct, "argument", i)
    for i, text in enumerate((*samples, "A\0B\r\n中", "\0\0\0", "".join(map(chr, table)))):
        p = root/f"文件 Ω {i} ! %.lean"
        raw = text.encode()
        p.write_bytes(raw)
        rc, correct = model(text, True, table)
        require(run(app, root, ["--file", p], rc) == correct, "file", i)
        require(p.read_bytes() == raw, "file was modified")
    invalid = (b"\xff", b"\x80", b"\xbf", b"\xc0\x80", b"\xc1\xbf", b"\xc2", b"\xe0\x80\x80",
               b"\xe1\x80", b"\xe1\x80\x41", b"\xed\xa0\x80", b"\xed\xbf\xbf",
               b"\xf0\x80\x80\x80", b"\xf0\x90\x80", b"\xf4\x90\x80\x80", b"\xf5\x80\x80\x80",
               b"\xf4\x8f\xbf\x7f", b"\xf8\x80\x80\x80\x80", b"\xef\xbb", b"\xf0\n")
    for i, suffix in enumerate(invalid):
        p = root/f"truncated{i}"
        p.write_bytes(b"\xef\xbb\xbfA\t\r\n" + b"X" * 257 + suffix)
        require(b"Invalid Unicode" in run(app, root, ["--file", p], 4), i)
    for bad in (["\ud800", "\udc00", "\ud800z", "\udc00\ud800"] if os.name == "nt" else
                [b"\xed\xa0\x80", b"\xff", b"\xc0\x80", b"\xf4\x90\x80\x80"]):
        run(app, root, ["--text", bad], 4)
    exact = root/"eight.lean"
    exact.write_bytes(b"A" * 8388608)
    require(run(app, root, ["--file", exact], 0) ==
            b"characters 8388608  listed 8388608  outside 0  shown 0\n", "8 MiB limit")
    over = root/"over.lean"
    over.write_bytes(b"A" * 8388609)
    run(app, root, ["--file", over], 5)
    print(f"PASS - 1112064 scalars, {len(samples)} arguments, {len(samples)+3} files, "
          f"{len(invalid)+4} encoding errors, eight usage errors, missing file and both size limits")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("application", type=Path)
    p.add_argument("--rows", type=Path, default=Path(__file__).with_name("Expected.txt"))
    p.add_argument("--swapped", type=Path)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    root = a.out.resolve()
    root.mkdir()
    check(a.application.resolve(strict=True), root, a.rows.resolve(strict=True),
          a.swapped.resolve(strict=True) if a.swapped else None)
