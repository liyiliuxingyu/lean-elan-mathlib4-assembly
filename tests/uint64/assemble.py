#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check canonical UInt64 text independently of the platform assembler."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

ASSEMBLE = "--assemble-u64"
LEAN = Path(sys.argv[1]).resolve(strict=True)
ENV = dict(os.environ, PATH="")


def invoke(*args, data=b"", status=0):
    p = subprocess.run([str(LEAN), *map(str, args)], input=data, env=ENV,
                       capture_output=True, timeout=60)
    if p.returncode != status or (status and (p.stdout or not p.stderr)):
        raise AssertionError((args, status, p.returncode, p.stdout[:100], p.stderr[:200]))
    if status == 1 and p.stderr.strip() != b"lean: expected canonical native UInt64 assembly":
        raise AssertionError(p.stderr[:100])
    return p.stdout


def verify(text):
    src = text.encode()
    listing = invoke("--compile-u64", "-", data=src)
    raw = invoke("--compile-u64-o", "-", "-", data=src)
    if not listing or invoke(ASSEMBLE, "-", "-", data=listing) != raw:
        raise AssertionError(text[:120])
    if invoke("--disassemble-u64-o", "-", data=raw) != listing:
        raise AssertionError("decoded text differs")
    return listing, raw


def replace(text, old, new):
    if old not in text:
        raise AssertionError(old)
    return text.replace(old, new, 1)


def main():
    mixed = ("def before (x y : UInt64) : UInt64 := if x < y then x+1 else y+2\n"
             "def lastValue (a b c d e f : UInt64) : UInt64 := before a (before e f)\n")
    assembly, obj = verify(mixed)
    verify("def slots (x : UInt64) : UInt64 := " +
           "".join(f"let y{i} := x + {i}; " for i in range(28)) + "y27\n")
    verify("def nested (x y : UInt64) : UInt64 := if x == y then "
           "(if x < 3 then x else y) else (if x > 4 then y else (if y == 0 then 1 else x))\n")
    funcs = "".join(f"def f{i} (x : UInt64) : UInt64 := x + {i}\n" for i in range(257))
    verify(funcs + "def f (x : UInt64) : UInt64 := f128 (f256 (f0 (f222 (f4 x))))\n")

    # An edit must affect the encoded program just like changing its Lean input.
    mix = "def mix (x y : UInt64) : UInt64 := (x - y) * 3 + x\n"
    listing, _ = verify(mix)
    changed, expected = verify(mix.replace("* 3", "* 5"))
    edit = replace(listing, b"0x0000000000000003", b"0x0000000000000005")
    if edit != changed or invoke(ASSEMBLE, "-", "-", data=edit) != expected:
        raise AssertionError("modified literal")
    _, sub = verify(mix.replace(" + x", " - x"))
    if invoke(ASSEMBLE, "-", "-", data=replace(listing, b"add rax", b"sub rax")) != sub:
        raise AssertionError("modified operation")

    bad = [b"", b"not assembly", obj, b"\0", b"\xef\xbb\xbf"*2+assembly, assembly+b"\r",
           assembly+b"\n", assembly+b"\0", b"\r"+assembly, assembly+b".byte 0\n",
           assembly.replace(b"    ", b"\t"), assembly.replace(b"\n", b"\r"),
           b"x"*(4*1024*1024+1), assembly+assembly,
           replace(assembly, b"    push rbp\n", b""), replace(assembly, b"    push rdi\n", b""),
           replace(assembly, b"    push rsi\n", b"    push rdx\n"),
           replace(assembly, b"    pop rsi\n", b"    pop rdi\n"),
           replace(assembly, b"    mov r11, rsp\n", b""),
           replace(assembly, b"    pop rax\n    leave\n", b"    leave\n"),
           replace(assembly, b"    add rax, r10\n", b"    nop\n"),
           replace(assembly, b"    push qword ptr [rbp-8]\n", b""),
           replace(assembly, b"    push qword ptr [rbp-8]\n", b"    push qword ptr [rbp-24]\n"),
           replace(assembly, b"    push qword ptr [rbp-8]\n", b"    push qword ptr [rbp-0x0000000000000008]\n"),
           replace(assembly, b"    push qword ptr [rbp-8]\n", b"    push qword ptr [rbp-0xffffffffffffffff]\n"),
           replace(assembly, b"call .Llean_u64_0000000000000000", b"call .Llean_u64_0000000000000001"),
           replace(assembly, b".Llean_u64_else_0000000000000000:", b".Llean_u64_else_0000000000000001:"),
           replace(assembly, b".Llean_u64_join_0000000000000000:", b""),
           replace(assembly, b"    jmp .Llean_u64_join_", b"    jmp .Llean_u64_else_"),
           replace(assembly, b"    jae ", b"    jmp "),
           replace(assembly, b"    pop rax\n    leave\n", b"    push rax\n    pop rax\n    leave\n")]
    for value in (b"", b"0", b"f"*17, b"g"*16, b"B"*16, b"0"*15+b"/"):
        bad.append(replace(assembly, b"0x0000000000000001", b"0x"+value))
    for label in (b".Llean_u64_", b".Llean_u64_else_", b".Llean_u64_join_"):
        for index in (b"0"*15+b"2", b"f"*16):
            bad.append(replace(assembly, label+b"0"*16, label+index))
    for end in (1, 17, 32, 75, len(assembly)//2, len(assembly)-1):
        bad.append(assembly[:end])
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        src, dst = root/"编辑 ! & 空格.s", root/"编辑 ! & 空格.o"
        src.write_bytes(b"\xef\xbb\xbf"+edit.replace(b"\n", b"\r\n"))
        invoke(ASSEMBLE, src, dst)
        invoke(ASSEMBLE, src, dst, status=2)
        if dst.read_bytes() != expected:
            raise AssertionError("CRLF, BOM or no overwrite")
        # Run only the image independently reproduced from the fixed edited Lean source.
        exe = root / "edited.exe"
        invoke("--link-u64-o", dst, exe)
        result = subprocess.run([str(exe), "7", "2"], env=ENV, capture_output=True, timeout=30)
        if result.returncode or result.stdout != b"32\n" or result.stderr:
            raise AssertionError(result)
        blocked = root/"invalid.o"
        invoke(ASSEMBLE, status=2)
        invoke(ASSEMBLE, src, status=2)
        invoke(ASSEMBLE, src, blocked, "-", status=2)
        invoke(ASSEMBLE, root/"absent", blocked, status=2)
        for i, sample in enumerate(bad):
            try:
                invoke(ASSEMBLE, "-", blocked, data=sample, status=1)
                if blocked.exists():
                    raise AssertionError("output created on error")
            except AssertionError as ex:
                raise AssertionError((i, len(sample))) from ex
        invoke(ASSEMBLE, "-", "-", data=bad[-1], status=1)
    print(f"UInt64 assembler: exact objects, 2 edited operations, 7 2 -> 32, BOM and CRLF, "
          f"{len(bad)} rejected texts and 5 I/O or usage errors")


if __name__ == "__main__":
    main()
