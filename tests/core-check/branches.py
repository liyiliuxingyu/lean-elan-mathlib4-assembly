#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check direct and imported branch and witness proofs in v2, ltar, and split v5."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import shutil
import subprocess
import sys

from native import Fixture, HERE, require
from relations import build
sys.path.insert(0, str(HERE.parent/"v5"))
from proofs import Module, prepare

BRANCH = ("BranchTests", "BranchForward")
WITNESS = ("WitnessTests", "WitnessForward")


class V2(Module):
    """Use the same absolute-address test operations on a trusted v2 image."""
    def __init__(self, path):
        f = Fixture(path)
        self.images = {path: (f.base, f.data)}
        self.info = {name: off+f.base for name, off in f.infos.items()}

    def where(self, addr, n):
        p, (base, data) = next(iter(self.images.items()))
        require(base+96 <= addr and addr+n <= base+len(data), addr, n)
        return p, data, addr-base


def verify(exe, saved, work, split, stems):
    witness = stems == WITNESS
    if witness:
        good = "make alt pack lift map preserve eliminate dep forget oneBeta twoBeta".split()
        unsupported = ("extra",)
        forwarded = ("acrossPack", "acrossMap", "acrossWitness")
    else:
        good = ("inFirst inSecond parallel cases swap dependent "
                "signal color lowBeta highBeta nested stuck").split()
        unsupported = ("wrongShape", "third")
        forwarded = ("useSignal", "flipChoice", "useHigh")
    module = stems[0]
    folder = work/"分支 测试"
    shutil.copytree(saved, folder)
    path = folder/(module+".olean")
    env = dict(os.environ, HOME=str(work), ELAN_HOME=str(work/"private"),
               LEAN_PATH=str(folder), PATH="")
    counts = [0, 0]
    mutations = 0

    def check(key, code=0, ext="olean", forward=False, args=(), core=False):
        stem = stems[int(forward)]
        name = key if forward else module+"."+key
        result = subprocess.run([exe, folder/(stem+"."+ext), name, *args], input=b"",
                                capture_output=True, cwd=work, env=env, timeout=90)
        require(result.returncode == code and not result.stdout and
                bool(result.stderr) == bool(code), stem, name, args, mutations,
                result.returncode, result.stdout[:120], result.stderr[:150])
        if code:
            require((not core and b"unsupported" in result.stderr) or
                    b"rejected by core" in result.stderr, mutations, key, result.stderr[:150])
        counts[code] += 1

    formats = ["olean"]
    if not split and path.with_suffix(".ltar").is_file():
        formats.append("ltar")
    for ext in formats:
        for key in good:
            check(key, ext=ext)
        for key in unsupported:
            check(key, 1, ext)
        for key in forwarded:
            check(key, 1, ext, True)
            check(key, 0, ext, True, ("--lean-path",))
            check(key, 0, ext, True, (module+"="+str(path.with_suffix("."+ext)),))
    if split:
        batch = subprocess.run([exe, path, "--all"], env=env, cwd=work, input=b"",
                               capture_output=True, timeout=120)
        rows = batch.stdout.decode("ascii").splitlines()
        expected = (["checked\t"+module+"."+k for k in good] +
                    ["unsupported\t"+module+"."+k for k in unsupported])
        require(batch.returncode == 1 and not batch.stderr and
                sorted(rows[:-1]) == sorted(expected) and
                rows[-1] == f"module\t{len(expected)}\t{len(good)}\t{len(unsupported)}\t0",
                batch.returncode, batch.stderr[:160], rows)

    # Parse only files created by the pinned Lean compilers. Mutate an
    # independent private copy, restore it on every path, invoke only ASM.
    m = (Module if split else V2)(path)
    word = m.word

    def val(key):
        return m.value(module+"."+key)

    def cv(key):
        return word(val(key)+8)

    def bad(key, slot, new, size=8, core=False):
        nonlocal mutations
        p, data, off = m.where(slot, size)
        raw = new.to_bytes(size, "little")
        require(data[off:off+size] != raw, "unchanged", mutations, key, slot, new)
        mutations += 1
        p.write_bytes(data[:off]+raw+data[off+size:])
        try:
            check(key, 1, core=core)
        finally:
            p.write_bytes(data)

    if witness:
        witness_changes(word, val, cv, bad, split)
    else:
        branch_changes(word, val, cv, bad, split)
    print(f"{module} ({'v5' if split else 'v2'}): {sum(counts)} checks, "
          f"{counts[0]} accepted, {counts[1]} rejected or unsupported, "
          f"including {mutations} mutations")


def branch_changes(word, val, cv, bad, split):
    for key, other in (("lowBeta", "highBeta"), ("highBeta", "lowBeta"),
                       ("signal", "color"), ("inFirst", "parallel"),
                       ("parallel", "inFirst"), ("inFirst", "inSecond")):
        bad(key, val(key)+16, word(val(other)+16), core=True)

    for name, other, key, first, second, alt in (
            ("Signal", "Color", "signal", "low", "high", "red"),
            ("Choice", "Alt", "dependent", "first", "second", "first")):
        bit = name == "Signal"
        ty, rec = val(name), val(name+".rec")
        bad(key, ty+16, 5 if bit else 1)
        bad(key, ty+24, 3)
        for off in (32, 40):
            bad(key, ty+off, word(val(other)+off))
        bad(key, ty+48, 3)
        for off in range(56, 63 if split else 59):
            bad(key, ty+off, 1 ^ (word(ty+56) >> (8*(off-56)) & 255), 1)
        bad(key, cv(name)+24, word(cv("Choice" if bit else "Signal")+24))
        pair = word(ty+40)
        bad(key, pair+16, 1)
        bad(key, word(pair+16)+8, word(pair+8))
        for i, short in enumerate((first, second)):
            label = name+"."+short
            ctor = val(label)
            bad(key, ctor+16, word(cv(other)+8))
            bad(key, ctor+24, 1 if i else 3)
            bad(key, ctor+32, 3)
            bad(key, ctor+40, 3 if bit else 1)
            bad(key, ctor+48, 1, 1)
            bad(key, cv(label)+24, word(cv(other+"."+alt)+24))
        bad(key, rec+16, word(val(other+".rec")+16))
        for off, value in ((24, 3), (32, 3), (40, 1), (48, 3)):
            bad(key, rec+off, value)
        for off in (64, 65):
            bad(key, rec+off, 1, 1)
        bad(key, cv(name+".rec")+24, word(cv(other+".rec")+24))
        rules = word(rec+56)
        if split and not bit:
            require(rules == 1, "unexpected Prop rules")
            bad(key, rec+56, word(val("Signal.rec")+56))
            continue
        a, b = word(rules+8), word(word(rules+16)+8)
        bad(key, rec+56, 1)
        bad(key, rules+8, b)
        for row, wrong in ((a, b), (b, a)):
            bad(key, row+8, word(wrong+8))
            bad(key, row+16, 3 if bit else 1)
            bad(key, row+24, word(wrong+24))

    sort = word(cv("Signal")+24)
    bad("signal", sort+8, 1)
    bad("signal", word(sort+8)+8, word(sort+8))
    bad("signal", cv("Signal.rec")+16, 1)
    bad("inFirst", cv("Choice.first")+24, word(cv("Choice.second")+24))


def witness_changes(word, val, cv, bad, split):
    for key, other in (("make", "alt"), ("alt", "make"), ("make", "pack"),
                       ("pack", "make"), ("preserve", "dep"), ("dep", "preserve")):
        bad(key, val(key)+16, word(val(other)+16), core=True)

    for name, key, other in (("Has", "preserve", "Other"), ("SomeCase", "dep", "Has")):
        inductive, ctor, rec = (val(name+s) for s in ("", ".intro", ".rec"))
        bad(key, inductive+16, 5 if name == "Has" else 3)
        bad(key, inductive+24, 3)
        for off in (32, 40):
            bad(key, inductive+off, word(val(other)+off))
        bad(key, inductive+48, 3)
        for off in range(56, 63 if split else 59):
            bad(key, inductive+off, 0 if split and off == 58 else 1, 1)
        for suffix in ("", ".intro", ".rec"):
            bad(key, cv(name+suffix)+16, 1)
        opposite = "Has" if name == "SomeCase" else "SomeCase"
        for suffix in ("", ".intro", ".rec"):
            bad(key, cv(name+suffix)+24, word(cv(opposite+suffix)+24))
        bad(key, ctor+16, word(cv(other)+8))
        bad(key, ctor+24, 3)
        bad(key, ctor+32, 1)
        bad(key, ctor+40, 1)
        bad(key, ctor+48, 1, 1)
        bad(key, rec+16, word(val(other+".rec")+16))
        for off, value in ((24, 1), (32, 3), (40, 1), (48, 1)):
            bad(key, rec+off, value)
        for off in (64, 65):
            bad(key, rec+off, 1, 1)
        rules = word(rec+56)
        if split:
            require(rules == 1, "unexpected witness rules")
            bad(key, rec+56, word(inductive+40))
        else:
            rule = word(rules+8)
            bad(key, rec+56, 1)
            bad(key, rule+8, word(cv(other+".intro")+8))
            bad(key, rule+16, 1)
            other_rule = word(word(val(opposite+".rec")+56)+8)
            bad(key, rule+24, word(other_rule+24))
    # Change the dependent proof field p x to a domain of the wrong shape.
    body = word(cv("SomeCase.intro")+24)
    for _ in range(3):
        body = word(body+24)
    bad("pack", body+16, word(cv("Has")+24))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("checker", type=Path)
    parser.add_argument("--v5", action="store_true", help="use split Lean 4.39 fixtures")
    parser.add_argument("--witness", action="store_true", help="test one or two witness fields")
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--lean", type=Path, help="path to a copied compiler")
    src.add_argument("--prepared", type=Path)
    parser.add_argument("--leantar", type=Path)
    parser.add_argument("--save", type=Path)
    parser.add_argument("--scratch", type=Path)
    opts = parser.parse_args()
    stems = WITNESS if opts.witness else BRANCH
    if (not opts.lean and (opts.save or opts.leantar)) or (opts.v5 and opts.leantar):
        parser.error("--save needs --lean and --leantar requires a v2 compiler")
    with TemporaryDirectory(dir=opts.scratch) as temp:
        here = Path(temp).resolve()
        if opts.lean:
            folder = opts.save.resolve() if opts.save else here/"prepared"
            compiler = opts.lean.resolve(strict=True)
            if opts.v5:
                prepare(compiler.parent.parent, folder, stems)
            else:
                build(folder, compiler, opts.leantar.resolve() if opts.leantar else None, stems)
        else:
            folder = opts.prepared.resolve()
        verify(opts.checker.resolve(strict=True), folder, here, opts.v5, stems)
