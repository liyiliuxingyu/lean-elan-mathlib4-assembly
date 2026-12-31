#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Differential tests of the supported static subset, on Linux and Windows."""
import argparse
import hashlib
import itertools
import json
import os
from pathlib import Path
import subprocess
import tempfile


def check(ok, why):
    if not ok:
        raise AssertionError(why)


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def run(d, *cmd, want=0):
    p = subprocess.run(cmd, cwd=d, capture_output=True, timeout=60, stdin=subprocess.DEVNULL)
    check(p.returncode == want, (cmd[:6], p.returncode, p.stderr[:250]))
    return p


def generate(root):
    root.mkdir()
    rows = []
    preamble = ".intel_syntax noprefix\n.text\n.globl _start\n_start:\n"
    stack = '\n.section .note.GNU-stack,"",@progbits\n'
    stop = "xor edi,edi; mov eax,60; syscall\n"

    def obj(name, source, note="yes", marker=True):
        file = name+".o"
        (root/(name+".s")).write_text(source+(stack if marker else "\n"), encoding="ascii")
        run(root, "as", "--64", "-mx86-used-note="+note, "-o", file, name+".s")
        return file

    def elf(name, *objects):
        run(root, "ld", "-m", "elf_x86_64", "-static", "--no-undefined", "-e", "_start",
            "--build-id=none", "-s", "-o", name+".ref", *objects)
        rows.append([name, "_start", *objects])

    def archive(name, *objects):
        run(root, "ar", "rcsD", name+".ref", *objects)
        rows.append([name, "-", *objects])

    for note, ro, bss, data in itertools.product(("yes", "no"), range(2), range(2), range(2)):
        name = f"segments-{note}-{ro}{bss}{data}"
        s = preamble+stop
        if ro:
            s += '.section .rodata; .ascii "Hello!"\n'
        if bss:
            s += ".bss; .balign 16; .skip 200\n"
        if data:
            s += ".data; .balign 4; .long 127\n"
        elf(name, obj(name, s, note))

    for n, width, cfi, data in itertools.product((16, 2304, 3904, 4096, 8192),
                                                 (132, 849, 3100), range(2), range(2)):
        name = f"layout-{n}-{width}-{cfi}{data}"
        s = preamble+(".cfi_startproc\n"+stop+".cfi_endproc\n" if cfi else stop)
        s += f".section .rodata; .skip {width}\n"
        if data:
            s += ".data; .long 1\n"
        s += f".bss; .balign 16; .skip {n}\n"
        elf(name, obj(name, s))

    # When aligning the next section consumes the final bytes of a
    # page, a separate extra page changes every reference to .bss.
    for tail,align,bss,data in itertools.product((0,1,8,15,16,17,24,31,32,33,48,64,127),(16,32),(8,16,24,104,4080,4096,4200),(0,1)):
        name = f"boundary-{tail}-{align}-{bss}-{data}"
        s = preamble+"lea r10,[rip+at_boundary]\n"+stop
        s += f".section .rodata; .skip {12288-tail}\n"
        if data:
            s += f".data; .balign {align}; .long 1\n"
        s += f".bss; .balign {align}; at_boundary: .skip {bss}\n"
        elf(name,obj(name,s))

    # The directory contains a backwards dependency and a duplicate
    # definition in a member that must never be loaded.
    start = obj("main", preamble+"call alpha; sub eax,42; mov edi,eax; mov eax,60; syscall")
    a = obj("alpha", ".text; .globl alpha; alpha: call beta; ret")
    b = obj("beta-long-member", ".text; .globl beta; beta: mov $42,%eax; ret")
    duplicate = obj("never-select-this", ".text; .globl _start; _start: ud2")
    archive("short.a", a)
    archive("backward.a", b, a, duplicate)
    elf("resolve", start, "backward.a.ref")
    elf("forward", start, a, b)
    absolute = obj("constants", preamble+"""
mov r8d, OFFSET value
mov r9, OFFSET value
lea r10,[rip+value]
mov r11,[rip+pointer]
sub r8,r10
sub r9,r11
or r8,r9
mov edi,r8d
mov eax,60
syscall
.data
.balign 8
pointer: .quad value
.section .rodata
value: .long 99
""")
    elf("pointers", absolute)
    for n in range(1, 16):
        first = obj(f"entry-{n}", preamble+"call aligned\n"+stop+f".fill {n},1,0x90")
        if n == 1:
            obj("align", ".text; .balign 16; .globl aligned; aligned: ret")
        elf(f"pad-{n}", first, "align.o")
    obj("no-stack", preamble+stop, marker=False)
    obj("exec-stack", preamble+stop+'.section .note.GNU-stack,"x",@progbits', marker=False)
    obj("unsupported", preamble+stop+'.section .custom,"a"; .long 42')
    obj("got", preamble+"mov rax,[rip+alpha@GOTPCREL]; ret")
    obj("no-entry", ".text; .globl nothing; nothing: ret")
    obj("not-code", ".text; ret; .data; .globl _start; _start: .long 42")
    obj("duplicate", preamble+stop)
    run(root, "ar", "rcSD", "unindexed.a", a, b)
    (root/"cases.json").write_text(json.dumps(rows), encoding="ascii")


def exercise(tool, refs, out, execute):
    out.mkdir()
    cases = json.loads((refs/"cases.json").read_text(encoding="ascii"))
    for name, entry, *inputs in cases:
        target = out/name
        ref = refs/(name+".ref")
        h = sha(ref)
        args = ["--archive-expect", h] if entry == "-" else ["--expect", h, entry]
        # Feed the newly assembled archive to the native linker.
        paths = [out/x[:-4] if x.endswith(".a.ref") else refs/x for x in inputs]
        run(out, tool, *args, target, *paths)
        check(target.read_bytes() == ref.read_bytes(), name)
        if execute and entry != "-":
            run(out, target)
    print("PASS", len(cases), "GNU comparisons including layout, alignments and archive order")
    old = out/"unchanged"
    old.write_bytes(b"original")
    new = out/"invalid"
    start = refs/"main.o"
    full = refs/"duplicate.o"
    a = refs/"alpha.o"
    b = refs/"beta-long-member.o"
    ar = out/"backward.a"
    common = ["--entry", "_start", new]
    negatives = [
        [], ["--help", "extra"], ["--entry", "_start", new], ["--entry", "", new, full],
        ["--entry", "_start", old, full], ["--archive", old, a],
        ["--expect", "0"*64, "_start", new, full], ["--expect", "bad", "_start", new, full],
        ["--archive-expect", "0"*64, new, a], ["--archive", new, a, a],
        ["--archive", new, a, ar], [*common, refs/"not-there.o"],
        [*common, ar], [*common, ar, start], [*common, start, refs/"unindexed.a"],
        [*common, start], [*common, start, a], [*common, start, a, a, b],
        [*common, full, full], [*common, full, a, b, "--group", "Z", full],
        [*common, "--end-group", full], [*common, "--group", "-", "--end-group", full],
        [*common, "--group", "x", "--group", "y", full, "--end-group", "--end-group"],
        [*common, "--group", "+", full, "--end-group"], [*common, "--group", "x", start, ar],
        [*common, refs/"no-stack.o"], [*common, refs/"exec-stack.o"],
        [*common, refs/"unsupported.o"], [*common, refs/"got.o", a, b],
        [*common, refs/"no-entry.o"], [*common, refs/"not-code.o"],
    ]
    for args in negatives:
        p = run(out, tool, *args, want=2)
        check(p.stderr and not p.stdout and old.read_bytes() == b"original"
              and not new.exists(), args[:4])
    print("PASS", len(negatives), "refusals, preserving earlier files")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tool", type=Path)
    p.add_argument("--make", type=Path, help="also keep the Linux reference cases")
    p.add_argument("--use", type=Path, help="reuse the Linux cases on another host")
    a = p.parse_args()
    check(not (a.make and a.use), "choose one reference mode")
    with tempfile.TemporaryDirectory() as tmp:
        refs = (a.use or a.make or Path(tmp)/"Cases").resolve()
        if not a.use:
            generate(refs)
        exercise(a.tool.resolve(strict=True), refs, Path(tmp)/"Run", not a.use and os.name == "posix")


if __name__ == "__main__":
    main()
