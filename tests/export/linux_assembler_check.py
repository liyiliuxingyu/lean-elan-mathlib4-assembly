#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the native ELF assembler and check its output with a separate ELF reader."""
from pathlib import Path
import sys
import tempfile

from linux_object_check import SOURCE, check, run, sample


def verify(exe, reader, folder):
    raw = sample()
    src, obj, ref = folder / "还原 1.s", folder / "写回 1.o", folder / "参考.o"
    src.write_bytes(SOURCE)
    ref.write_bytes(raw)
    check(b"Usage" in run(exe, "--help"))
    for args in [(), (src,), ("--bad", src, ref), ("--check", src, folder), (folder, obj)]:
        run(exe, *args, status=1)
    run(exe, src, obj)
    check(obj.read_bytes() == raw and run(reader, obj, "-") == SOURCE)
    check(run(exe, "--check", src, ref).startswith(b"MATCH:"))
    for dst in (obj, src):
        run(exe, src, dst, status=1)
    check(obj.read_bytes() == raw and src.read_bytes() == SOURCE)
    for text in [SOURCE.replace(b"\n", b"\r\n"), b"\xef\xbb\xbf" + SOURCE,
                 SOURCE.rstrip(b"\n"), SOURCE.replace(b"branch3_16", b"branch3_99")]:
        src.write_bytes(text)
        run(exe, "--check", src, ref)
    src.write_bytes(SOURCE)
    for at in [0, 4, 8, 65, 248, 296, 400, len(raw)-1]:
        ref.write_bytes(raw[:at] + bytes([raw[at] ^ 1]) + raw[at+1:])
        run(exe, "--check", src, ref, status=1)
    changed = SOURCE.replace(b"\tje\t", b"\tjne\t").replace(b"+ 16]", b"+ 24]")
    changed = changed.replace(b"\tjmp\t", b"\tpxor\txmm0, xmm0\n\tjmp\t")
    changed = changed.replace(b"demo,27", b"demo,31")
    src.write_bytes(changed)
    edit = folder / "编辑.o"
    run(exe, src, edit)
    data = edit.read_bytes()
    check(data[67:69] == b"\x75\x15" and data[80] == 24)
    check(run(reader, edit, "-") == changed.replace(b"branch3_16", b"branch3_1a"))
    run(exe, "--check", src, edit)
    run(exe, "--check", src, obj, status=1)
    # Truncated text, incorrect section order, missing labels, bad instruction
    # forms, inconsistent sizes, unknown modifiers and executable directives.
    cases = [b"", raw, SOURCE[:128], SOURCE[:-34], b"\xff\xfe" + SOURCE, b"\x00" + SOURCE,
             SOURCE + b"\tret\n", SOURCE + b"\t.addrsig\n"]
    for old, new in [
        (b"\"input.c\"", b'""'), (b".Lsec3:", b".Lsec2:"), (b".Lsec3:", b".Lsec99999:"),
        (b".Lsec5:", b".Lsec4:"), (b".Lsec3:", b""), (b".p2align 4", b".p2align 5"),
        (b".p2align 4", b".p2align " + b"9"*60), (b"@progbits", b"@strtab"),
        (b"demo:\n", b"demo:\ndemo:\n"), (b"demo:\n", b""), (b".size demo,27", b".size demo,28"),
        (b".size demo,27", b".size demo,25"), (b".size demo,27", b".size note,27"),
        (b".globl demo", b".globl demo\n\t.globl demo"), (b",@function", b",@object"),
        (b"@GOTPCREL", b"@bad"), (b"@PLT", b"@bad"), (b".Lbranch3_16:", b""),
        (b"\tje\t", b"\tunknown\t"), (b"rdi, rdi", b"rdi, edi"), (b"4*rax", b"4*rsp"),
        (b"4*rax", b"3*rax"), (b"+ 16]", b"+ 2147483648]"), (b"\tret\n", b"\tret\x00\n"),
        (b"\tmov\t", b"\t.byte 0x90\n\tmov\t"), (b"item@GOTPCREL", b".Lsec300"),
        (b"\tret\n", b"\t.include \"other.s\"\n"), (b"\tret\n", b"\t.incbin \"other.o\"\n"),
        (b"\"Lean ELF\"", b"\"Lean ELF"), (b"Lean ELF", b"Lean \\qF"),
        (b".addrsig_sym worker", b".addrsig_sym .Lbranch3_16"),
        (b".addrsig_sym worker", b".addrsig_sym .Lsec33"),
    ]:
        check(old in SOURCE)
        cases.append(SOURCE.replace(old, new))
    dst = folder / "invalid.o"
    for i, data in enumerate(cases):
        src.write_bytes(data)
        if run(exe, src, dst, status=1) or dst.exists() or src.read_bytes() != data:
            raise AssertionError(("changed input or left output", i))
    print(f"ELF assembler: exact object, edits, symbolic branches and {len(cases)} invalid inputs passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        verify(Path(sys.argv[1]).resolve(strict=True), Path(sys.argv[2]).resolve(strict=True), Path(temp))
