#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise two-index order histories on pinned 4.39 modules and private scratch copies."""
import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from proof_fixtures import PIN
from proofs import Module, require
from rigid import invoke

OLD = {"control", "alternate", "Count.brecOn.eq"}
NEW = set(("Walk.brecOn Other.brecOn Climb.brecOn base advance identity eliminate "
           "lift second natBase natWalk order").split())
NAMES = OLD | NEW
BASE = "Walk.below"
CTOR0 = BASE + ".stop"
CTOR1 = BASE + ".more"
REC = BASE + ".rec"


def decl(item):
    return "History." + item


@contextmanager
def altered(img, addr, new):
    path, data, pos = img.where(addr, len(new))
    require(data[pos:pos+len(new)] != new, "unchanged variant", addr)
    try:
        path.write_bytes(data[:pos]+new+data[pos+len(new):])
        yield
    finally:
        path.write_bytes(data)


def u64(n):
    return struct.pack("<Q", n)


def atoms(img, item):
    """Edges of the type of one declaration in this small trusted fixture."""
    def visit(addr, depth):
        require(depth < 32, "unexpected telescope")
        x = img.word(addr)
        tag = img.word(x) >> 56
        if tag == 4:
            yield img.name(img.word(x+8)), addr, x
        elif tag == 0:
            yield img.word(x+8) >> 1, addr, x
        elif tag in (5, 7):
            for off in ((8, 16) if tag == 5 else (16, 24)):
                yield from visit(x+off, depth+1)
        else:
            require(tag == 3, "unexpected expression", tag)
    yield from visit(img.word(img.value(decl(item))+8)+24, 0)


def structural(img):
    # Parameter counts, indices, constructor list, safety, recursion and elimination flags.
    for name, offsets in [(BASE, (16, 24, 48)), (CTOR0, (24, 32, 40)),
                          (CTOR1, (24, 32, 40)), (REC, (24, 32, 40, 48, 56))]:
        value = img.value(decl(name))
        for off in offsets:
            yield (name, off), value+off, u64(img.word(value+off) ^ 2)
    for name, lo, hi in [(BASE, 56, 63), (CTOR0, 48, 49), (CTOR1, 48, 49), (REC, 64, 66)]:
        value = img.value(decl(name))
        for off in range(lo, hi):
            yield (name, off), value+off, bytes([(img.word(value+off) & 255) ^ 1])
    for name, off, other in [(BASE, 32, "Other.below"), (BASE, 40, "Other.below"),
                             (CTOR0, 16, "Other.below.stay"), (CTOR1, 16, "Other.below.further"),
                             (REC, 16, "Other.below.rec")]:
        yield (name, off), img.value(decl(name))+off, u64(img.word(img.value(decl(other))+off))
    # Structurally valid atoms from distinct orders. Some are on the same
    # domain, others on Nat. The constructor and parent identity both matter.
    replace = {"History.Walk": ("History.Other", "History.Climb", "History.Walk.below"),
               "History.Count": ("Nat",), "History.Count.next": ("Nat.succ",),
               "History.Walk.stop": ("History.Other.stay",),
               "History.Walk.more": ("History.Other.further",),
               "History.Walk.below": ("History.Other.below",),
               "History.Walk.below.stop": ("History.Other.below.stay",),
               "History.Walk.below.more": ("History.Other.below.further",), 8: (7,)}
    lookup = {key: x for item in ("Climb.below.rec", "Other.below.rec", REC)
              for key, addr, x in atoms(img, item)}
    seen = set()
    for item in (BASE, CTOR0, CTOR1, REC):
        for key, addr, x in atoms(img, item):
            for other in replace.get(key, ()):
                if (addr, other) not in seen:
                    seen.add((addr, other))
                    yield (item, key, other), addr, u64(lookup[other])


def report(checker, work, env, previous=False):
    p = invoke(checker, work, env, ["--explain", "History.olean", "--all", "--lean-path"])
    require(not p.stderr and p.returncode == int(previous), p.stderr[:300], p.returncode)
    lines = p.stdout.decode().splitlines()
    require(len(lines) == len(NAMES)+1, lines)
    require(lines[-1] == ("module\t15\t3\t12\t0" if previous else "module\t15\t15\t0\t0"), lines[-1])
    seen = set()
    for line in lines[:-1]:
        state, full, *detail = line.split("\t")
        key = full.removeprefix("History.")
        require(key in NAMES and key not in seen and full == decl(key), line)
        seen.add(key)
        if previous and key in NEW:
            require(state == "unsupported" and len(detail) == 3 and detail[1] == "inductive"
                    and detail[2].endswith(".below"), line)
        else:
            require(state == "checked" and not detail, line)
    return p.stdout


def verify(checker, work, env, previous):
    def check(name, bad=False):
        p = invoke(checker, work, env, ["--explain", "History.olean", decl(name), "--lean-path"])
        if bad:
            require(p.returncode == 1 and p.stdout == b"issue\tproof\tkernel\t-\n"
                    and b"rejected by core" in p.stderr, name, p.stdout, p.stderr[:250])
        else:
            require((p.returncode, p.stdout, p.stderr) == (0, b"", b""), name, p.stderr[:250])
    original = report(checker, work, env)
    if previous:
        report(previous, work, env, True)
    img = Module(work/"History.olean")
    for name in sorted(NEW):
        check(name)
        with altered(img, img.value(decl(name))+16, u64(img.body(decl("control")))):
            check(name, True)
    for name, other in [("lift", "alternate"), ("alternate", "lift")]:
        with altered(img, img.value(decl(name))+16, u64(img.body(decl(other)))):
            check(name)
            require(report(checker, work, env) == original, name)
    # Sharing of terms can expose a forged edge at the theorem type or the
    # parent before checking the recursor. An arbitrary failure is insufficient.
    total = 0
    for key, addr, data in structural(img):
        with altered(img, addr, data):
            p = invoke(checker, work, env, ["--explain", "History.olean",
                                            "History.eliminate", "--lean-path"])
            require(p.returncode == 1 and p.stdout in {
                b"issue\ttype\tinductive\tHistory.Walk.below\n",
                b"issue\ttype\tinductive\tHistory.Walk\n",
                b"issue\tproof\trecursor\tHistory.Walk.below.rec\n",
                b"issue\ttype\tkernel\t-\n"}, key, p.returncode, p.stdout, p.stderr[:240])
            message = b"rejected by core" if b"\tkernel\t" in p.stdout else b"unsupported or malformed"
            require(message in p.stderr, key, p.stderr[:240])
            total += 1
    require(total >= 60 and report(checker, work, env) == original, total)
    packed = invoke(checker, work, env, ["--pack-library", "--lean-path"], b"History\0")
    require(not packed.returncode and not packed.stderr and packed.stdout, packed.stderr[:300])
    p = invoke(checker, work, dict(env, LEAN_PATH=""), ["--explain", "--packed-library"], packed.stdout)
    require(p.returncode == 0 and not p.stderr and p.stdout.endswith(original),
            p.returncode, p.stderr[:300], p.stdout[-400:])
    return original, total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checker", type=Path)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--previous", type=Path, help="optional stage 116 checker")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--toolchain", type=Path, help="pinned 4.39 copy")
    source.add_argument("--sample", type=Path, help="existing exported 4.39 sample, with Init/Prelude")
    parser.add_argument("--export", type=Path, help="new cross-platform test directory")
    args = parser.parse_args()
    root = (args.toolchain or args.sample).resolve(strict=True)
    scratch = args.scratch.resolve(strict=True)
    if scratch.is_relative_to(root) or args.export and args.export.resolve().is_relative_to(root):
        parser.error("keep scratch and exports outside the inputs")
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        work = Path(tmp).resolve()
        lib = root/"lib/lean" if args.toolchain else root
        env = dict(os.environ, LEAN_PATH=os.pathsep.join((str(work), str(lib))),
                   LEAN_SYSROOT=str(root), ELAN_HOME=str(work/"unused"), LEAN_NUM_THREADS="1",
                   TEMP=str(work), TMP=str(work), TMPDIR=str(work), HOME=str(work))
        parts = ("", ".server", ".private")
        src = Path(__file__).with_name("History.lean").read_bytes().replace(b"\r\n", b"\n")
        (work/"History.lean").write_bytes(src)
        if args.toolchain:
            lean = root/"bin"/("lean.exe" if os.name == "nt" else "lean")
            require(subprocess.check_output([lean, "--githash"], cwd=work, env=env,
                                            timeout=300).strip() == PIN, "use Lean 4.39")
            subprocess.run([lean, "-j1", "-o", "History.olean", "History.lean"], cwd=work,
                           env=env, check=True, timeout=1800)
        else:
            require(src == (root/"History.lean").read_bytes().replace(b"\r\n", b"\n"),
                    "wrong sample source")
            for suffix in parts:
                shutil.copyfile(root/("History.olean"+suffix), work/("History.olean"+suffix))
        env["PATH"] = ""
        original, total = verify(args.checker.resolve(strict=True), work, env,
                                 args.previous.resolve(strict=True) if args.previous else None)
        if args.sample:
            require(original == (root/"report.tsv").read_bytes(), "sample mismatch")
        if args.export:
            dest = args.export
            dest.mkdir()
            (dest/"Init").mkdir()
            (dest/"History.lean").write_bytes(src)
            (dest/"report.tsv").write_bytes(original)
            for suffix in parts:
                for source, name in [(work, "History.olean"), (lib, "Init/Prelude.olean")]:
                    shutil.copyfile(source/(name+suffix), dest/(name+suffix))
    print(f"History: 15 checked, 12 incorrect proofs, 2 valid swaps, {total} structural negatives,"
          " restored and packed reports agree")


if __name__ == "__main__":
    main()
