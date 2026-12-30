#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise long COFF names using synthetic data definitions and real relocations."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess

PIN = "51ad06aea3902a7a042211c145706167851fa585fa1a524acdcf250e09aa61b1"


def require(value, *error):
    if not value:
        raise ValueError(*error)


def call(cwd, *args, rc=0):
    p = subprocess.run(args, cwd=cwd, capture_output=True, timeout=240, stdin=subprocess.DEVNULL)
    require(p.returncode == rc, cwd, args[0], p.returncode, p.stdout[:80], p.stderr[:240])
    return p.stdout+p.stderr


def program(entry, refs):
    # The only code we execute is this fixed loop and ExitProcess.
    # Names only label four-byte ordinals in a separate data section.
    head = f""".intel_syntax noprefix
.text
.globl {entry}
{entry}:
    sub rsp, 40
    lea r10, [rip+.Lrefs]
    xor r8d, r8d
    mov ecx, 1
1:  mov rax, [r10+r8*8]
    cmp [rax], r8d
    jne 2f
    inc r8d
    cmp r8d, {len(refs)}
    jb 1b
    xor ecx, ecx
2:  call ExitProcess
    ud2
.data
.balign 8
.Lrefs:
"""
    return head+"".join(f"    .quad {s}\n" for s in refs)


def batch(a, label, names, entry="win_start", group="", error=None, section="", old=False):
    folder = a.out/label
    folder.mkdir()
    require(len(set(names)) == len(names) and names, label)
    for n in names+[entry]:
        require(re.fullmatch("[A-Za-z_][A-Za-z0-9_]*", n), n)
    refs = [group+"_"+n for n in names] if group else names
    payload = "".join(f".globl {n}\n{n}:\n    .long {j}\n" for j, n in enumerate(names))
    if section:
        payload += f'.section {section},"dr"\n.byte 0\n'
    parts = [program(entry, refs), ".data\n"+payload]
    for k, text in zip(("Caller", "Data"), parts):
        (folder/(k+".s")).write_bytes(text.encode("ascii"))
        call(folder, a.assembler, "--64", k+".s", "-o", k+".o")
    inputs = ["Caller.o", "--group", group, "Data.o", "--end"] if group else ["Caller.o", "Data.o"]
    if error:
        output = call(folder, a.linker, "--entry", entry, "Denied.exe", *inputs, rc=1)
        require(error in output and not (folder/"Denied.exe").exists(), label, output)
        return
    if old:
        call(folder, a.classic, "--entry", entry, "Old.exe", *inputs)
    elif a.classic and len(max(names, key=len)) > 63:
        result = call(folder, a.classic, "--entry", entry, "Old.exe", *inputs, rc=1)
        require(not (folder/"Old.exe").exists() and b"Invalid COFF symbol" in result, label)
    # A group prefix is internal to the assembly linker. Recreate only
    # those data labels for the independent GNU link.
    if group:
        dat = ".data\n"+"".join(f".globl {n}\n{n}:\n    .long {j}\n" for j, n in enumerate(refs))
        (folder/"GNU.s").write_bytes(dat.encode())
        call(folder, a.assembler, "--64", "GNU.s", "-o", "GNU.o")
    call(folder, a.ld, "-m", "i386pep", "--subsystem", "console:6.1",
         "--major-os-version", "6", "--minor-os-version", "1", "--stack", "33554432,4194304",
         "--no-insert-timestamp", "--dynamicbase", "--nxcompat", "--disable-high-entropy-va",
         "-s", "-e", entry, "-o", "Expected.exe", "Caller.o", "GNU.o" if group else "Data.o", "-lkernel32")
    gold = (folder/"Expected.exe").read_bytes()
    pin = hashlib.sha256(gold).hexdigest()
    call(folder, a.linker, "--expect", pin, entry, "Actual.exe", *inputs)
    require((folder/"Actual.exe").read_bytes() == gold, label)
    if old:
        require((folder/"Old.exe").read_bytes() == gold, label)
    require(not call(folder, folder/"Actual.exe"), label)
    return f"{label}\t{len(names)}\t{max(map(len, names))}\t{pin}\n"


def boundaries(a):
    invalid = b"Invalid COFF symbol"
    batch(a, "Same", ["N"*62+"A", "N"*62+"B"], old=bool(a.classic))
    batch(a, "Extra", ["X"*64])
    batch(a, "End", ["Q"*4030+"A", "Q"*4030+"B"])
    batch(a, "Past", ["Q"*4032], error=invalid)
    batch(a, "Group", ["Z"*4015], group="G"*15)
    batch(a, "TooLong", ["Z"*4016], group="G"*15, error=invalid)
    batch(a, "Entry", ["Target"], entry="Start"+"x"*4026)
    batch(a, "LongEntry", ["Target"], entry="Start"+"x"*4027, error=b"Entry point")
    batch(a, "LongSection", ["Target"], section=".rdata$"+"X"*57, error=invalid)
    print("PASS - nine name, section, prefix and entry boundary tests", flush=True)


def catalog(a):
    require(hashlib.sha256(a.index.read_bytes()).hexdigest() == PIN, "unexpected function index")
    groups = []
    seen, group = set(), []
    with a.index.open("rb") as src:
        require(next(src).startswith(b"module\tsymbol\t"), "unknown columns")
        for row in src:
            name = row.split(b"\t", 2)[1].decode("ascii")
            if len(group) == 1024 or name in seen:
                groups.append(group)
                seen, group = set(), []
            group.append(name)
            seen.add(name)
    if group:
        groups.append(group)
    all_names = [n for group in groups for n in group]
    info = dict(labels=len(all_names), unique=len(set(all_names)), longest=max(map(len, all_names)),
                over_63=sum(len(x) > 63 for x in all_names), index_sha256=PIN, batches=len(groups))
    require(info["labels"] == 517741 and info["longest"] == 2236 and info["over_63"] == 282460, info)
    print(info, flush=True)
    def verify(item):
        n, names = item
        return batch(a, f"Set{n:04d}", names)
    with ThreadPoolExecutor(a.jobs) as pool, (a.out/"Results.tsv").open("x", encoding="ascii", newline="\n") as f:
        f.write("set\tlabels\tlongest\tpe_sha256\n")
        for n, row in enumerate(pool.map(verify, enumerate(groups)), 1):
            f.write(row)
            if n % 50 == 0:
                print("Checked", n, "sets", flush=True)
    info["results_sha256"] = hashlib.sha256((a.out/"Results.tsv").read_bytes()).hexdigest()
    (a.out/"Summary.json").write_bytes((json.dumps(info, sort_keys=True, indent=2)+"\n").encode())
    print("PASS - all names linked to synthetic data, byte comparison and execution", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("linker", type=Path)
    p.add_argument("--classic", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--index", type=Path, help="stage 132 Functions.tsv")
    p.add_argument("--as", dest="assembler", default="as")
    p.add_argument("--ld", default="ld")
    p.add_argument("--jobs", type=int, choices=range(1, 9), default=2)
    a = p.parse_args()
    a.linker = a.linker.resolve(strict=True)
    if a.classic:
        a.classic = a.classic.resolve(strict=True)
    a.out = a.out.resolve()
    a.out.mkdir()
    boundaries(a)
    if a.index:
        catalog(a)
