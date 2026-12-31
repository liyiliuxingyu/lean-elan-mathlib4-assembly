#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Link and run the same test driver against the object archive, GNU as and C controls."""
import argparse
import hashlib
from pathlib import Path
import struct
import subprocess
import sys
from cases import parse, unpack, save, digest
from verify import inspect_object, require, LEAF, machine


def archive(members):
    """GNU ar archive with a big-endian 32-bit symbol index."""
    def member(name, body):
        head = f"{name:16}{0:<12}{0:<6}{0:<6}{'644':8}{len(body):<10}\x60\n".encode()
        require(len(head) == 60, name)
        return head + body + b"\n" * (len(body) % 2)
    names = b"".join(k.encode() + b"\0" for k, _ in members)
    names += bytes(len(names) % 2)
    offsets = []
    pos = 8 + 60 + 4 + 4*len(members) + len(names)
    blobs = []
    for i, (name, data) in enumerate(members):
        one = member(f"{i:06d}.o/", data)
        offsets.append(pos)
        blobs.append(one)
        pos += len(one)
    index = struct.pack(">"+str(1+len(offsets))+"I", len(offsets), *offsets) + names
    return b"!<arch>\n" + member("/", index) + b"".join(blobs)


def prepare(inputs, outputs, out, target):
    out.mkdir(parents=True)
    require(digest((inputs / "Leaf.tsv").read_bytes()) == LEAF, "Leaf.tsv")
    elf = target == "elf"
    members, listings, functions, plans = [], [], [], []
    inc = [".data", ".balign 8", "table:"]
    trials = 0
    for n in range(35):
        def read(path):
            return unpack(path.read_bytes())
        stem = f"{target}{n:03d}"
        for c, obj, asm in zip(read(inputs / f"C{n:03d}.batch"), read(outputs / (stem + ".obj")),
                               read(outputs / (stem + ".asm")), strict=True):
            plan = parse(c)
            name, _, arg, box, fields, ref = plan
            inspect_object(obj, plan, elf)
            members.append((name, obj))
            listings.append(asm)
            functions.append(c)
            plans.append(plan)
            inc.extend([f".quad {name}", f".long {arg},{2*box+1 if box >= 0 else 0},{ref},{len(fields)}"])
            if fields:
                inc.append(".byte " + ",".join(map(str, fields)))
            if len(fields) < 32:
                inc.append(".zero "+str(32-len(fields)))
            trials += 13 + (2 if ref != 2 and arg >= 0 else 0)
    require(len(members) == len({m[0] for m in members}) == 17556, "unexpected set")
    success = f"PASS {len(plans)} functions, {trials} return and reference-count checks"
    inc += [f".equ entries,{len(plans)}", f".equ trials,{trials}", "success:",
            f'    .ascii "{success}\\n"', ".equ success_size,.-success", ""]
    save(out / "Plan.inc", "\n".join(inc).encode())
    save(out / "Leaf.a", archive(members))
    save(out / "Combined.s", b"".join(listings))
    save(out / "Control.c", b"#include <lean/lean.h>\n" + b"\n".join(functions) + b"\n")
    require(digest((out / "Control.c").read_bytes()) == "bdee9bcfbd89ba973411b0b8549484f3f79aecabe6a1290731b7def2b3ce767d", "control")
    print("Archive", target, digest((out/"Leaf.a").read_bytes()), flush=True)
    return plans, (success+"\n").encode()


def build(inputs, outputs, out, target, prefix="", controls=()):
    elf = target == "elf"
    out = out.resolve()
    controls = [c.resolve(strict=True) for c in controls]
    plans, success = prepare(inputs, outputs, out, target)
    def run(*args, data=False):
        p = subprocess.run(args, cwd=out, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE if data else None, check=False, timeout=2400)
        require(p.returncode == 0, (args, p.returncode, p.stdout))
        return p.stdout
    run(prefix+"as", "--64", *([] if elf else ["--defsym", "WIN64=1"]), "-I", out, "-o", "Probe.o",
        Path(__file__).resolve().with_name("Probe.s"))
    run(prefix+"as", "--64", "-o", "Combined.o", "Combined.s")
    run(prefix+"objcopy", "-j", ".text", "-O", "binary", "Combined.o", "Combined.bin")
    nm = run(prefix+"nm", "--defined-only", "Combined.o", data=True)
    symbols = {}
    for line in nm.decode().splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1] == "T":
            symbols[parts[2]] = int(parts[0], 16)
    require(len(symbols) == len(plans), "symbol count")
    text = (out / "Combined.bin").read_bytes()
    pos = 0
    for plan in plans:
        expected = machine(plan, elf)
        require(symbols[plan[0]] == pos and text[pos:pos+len(expected)] == expected, (pos, plan[0]))
        pos = (pos + len(expected) + 15) & -16
    print("GNU as verified", len(plans), "symbols and code ranges", flush=True)
    args = (["-m", "elf_x86_64", "-static", "--build-id=none", "-z", "noexecstack", "-e", "_start"] if elf else
            ["-m", "i386pep", "--subsystem", "console:6.1", "--major-os-version", "6", "--minor-os-version", "1",
             "--stack", "33554432,4194304", "--no-insert-timestamp", "--dynamicbase", "--nxcompat",
             "--disable-high-entropy-va", "-s", "-e", "win_start"])
    pairs = [("Direct", "Leaf.a"), ("Assembled", "Combined.o")]
    pairs.extend((f"Control{i}", p) for i, p in enumerate(controls))
    for stem, obj in pairs:
        path = out / (stem + ("" if elf else ".exe"))
        run(prefix+"ld", *args, "-o", path, "Probe.o", obj, *([] if elf else ["-lkernel32"]))
        data = run(path, data=True)
        require(data == success, (stem, data))
        save(out / (stem + ".txt"), data)
        print(stem, digest(path.read_bytes()), data.decode().strip(), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", type=Path)
    p.add_argument("outputs", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--target", choices=("coff", "elf"), default="coff" if sys.platform == "win32" else "elf")
    p.add_argument("--prefix", default="")
    p.add_argument("--controls", nargs="*", type=Path, default=[])
    build(**vars(p.parse_args()))
