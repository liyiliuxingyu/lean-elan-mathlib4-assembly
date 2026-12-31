#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify that an external field type becoming available cannot split a family identity."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from history import altered, u64
from proof_fixtures import PIN
from proofs import Module, require
from rigid import invoke
from structures import PARTS, MODE

NAMES = sorted("Owner."+x for x in "constructor disjoint double early late literal mixed separate".split())
EXPECTED = "\n".join(f"'{x}' does not depend on any axioms" for x in NAMES).encode()


def negative(img):
    u = img.word
    def body(name):
        term = img.body("Owner."+name)
        for _ in range(4):
            require(u(term) >> 56 == 6, name)
            term = u(term+24)
        require(u(term) >> 56 == 5, name)
        return term

    def check(term, family, bvar):
        for i in [0, bvar, 3]:
            require(u(term) >> 56 == 5, family)
            arg = u(term+16)
            require(u(arg) >> 56 == 0 and u(arg+8) == 2*i+1, family)
            term = u(term+8)
        require(u(term) >> 56 == 4 and img.name(u(term+8)) == "Owner."+family+".run", family)

    edge = body("separate")+16
    # Lean shares this Eq.refl node between the two proof bodies.
    require(u(u(body("disjoint")+8)+16) == body("separate"), "shared reflexivity proof")
    original = u(edge)
    other = u(u(body("disjoint")+16)+16)
    check(original, "Convert", 2)
    check(other, "Other", 1)
    require(original != other, "fixture")
    return edge, u64(other)


def entries(exe, env, work, flag, wrong=False):
    q = invoke(exe, work, env, [flag, "Owner.olean", "--all", "--lean-path"])
    require(q.returncode == int(wrong) and not q.stderr, q.stderr, q.stdout[:200])
    *rows, last = q.stdout.decode().splitlines()
    items = {name: (status, why) for status, name, *why in (line.split("\t") for line in rows)}
    require(sorted(items) == NAMES and len(items) == len(rows), items)
    for key, verdict in items.items():
        if wrong and key in {"Owner.separate", "Owner.disjoint"}:
            require(verdict == ("rejected", ["proof", "kernel", "-"]), verdict)
        else:
            require(verdict == ("checked", []), key, verdict)
    rejected = 2 if wrong else 0
    stats = [len(NAMES), len(NAMES)-rejected, 0, rejected]
    if flag == MODE:
        stats.append(0)
    require(last == "module\t"+"\t".join(map(str, stats)), last)
    return q.stdout


def test(work, env, apps):
    img = Module(work/"Owner.olean")
    edge, patch = negative(img)
    path, original, pos = img.where(edge, len(patch))
    results = {}
    rows = ["part\toffset\tbefore\tafter"]
    rows.append("\t".join([path.name, str(pos), original[pos:pos+8].hex(), patch.hex()]))
    results["Mutation.tsv"] = ("\n".join(rows)+"\n").encode()
    for flag in ("--explain", MODE):
        clean = entries(apps[0], env, work, flag)
        for exe in apps[1:]:
            require(entries(exe, env, work, flag) == clean, exe)
        packed = invoke(apps[0], work, env, ["--pack-library", "--lean-path"], b"Owner\0")
        require(packed.returncode == 0 and not packed.stderr, "pack")
        for args, data, ctx in [(["--library", "--lean-path"], b"Owner\0", env),
                                (["--packed-library"], packed.stdout, dict(env, LEAN_PATH=""))]:
            q = invoke(apps[0], work, ctx, [flag, *args], data)
            require(q.returncode == 0 and not q.stderr and q.stdout == b"unit\t0\tOwner.olean\n"+clean, args)
        with altered(img, edge, patch):
            wrong = entries(apps[0], env, work, flag, True)
            for exe in apps[1:]:
                require(entries(exe, env, work, flag, True) == wrong, exe)
        require(path.read_bytes() == original and entries(apps[0], env, work, flag) == clean, "restore")
        if flag != MODE:
            results.update({"Clean.tsv": clean, "Wrong.tsv": wrong})
    return results


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("programs", nargs="+", type=Path)
    cli.add_argument("--scratch", type=Path, required=True)
    cli.add_argument("--export", type=Path)
    src = cli.add_mutually_exclusive_group(required=True)
    src.add_argument("--toolchain", type=Path)
    src.add_argument("--sample", type=Path)
    opt = cli.parse_args()
    source = Path(__file__).with_name("Owner.lean").read_bytes()
    root = (opt.toolchain or opt.sample).resolve(strict=True)
    tmp = opt.scratch.resolve(strict=True)
    require(not tmp.is_relative_to(root), "scratch inside input")
    with tempfile.TemporaryDirectory(dir=tmp) as td:
        work = Path(td).resolve()
        env = dict(os.environ, HOME=td, USERPROFILE=td, TEMP=td, TMP=td, TMPDIR=td, LEAN_NUM_THREADS="1")
        (work/"Owner.lean").write_bytes(source)
        if opt.toolchain:
            lib = root/"lib/lean"
            cc = root/"bin"/("lean.exe" if os.name == "nt" else "lean")
            env.update(LEAN_PATH=str(lib), PATH=str(root/"bin"), LEAN_SYSROOT=str(root))
            require(PIN in invoke(cc, work, env, ["--version"]).stdout, "Lean version")
            q = subprocess.run([cc, "-j1", "-o", "Owner.olean", "Owner.lean"], cwd=work, env=env,
                               capture_output=True, stdin=subprocess.DEVNULL, timeout=600)
            require(q.returncode == 0 and not q.stderr and q.stdout.replace(b"\r\n", b"\n").strip() == EXPECTED,
                    q.stdout[:160], q.stderr[:160])
        else:
            lib = root
            require((root/"Owner.lean").read_bytes() == source, "fixture")
            for part in PARTS:
                shutil.copyfile(root/("Owner"+part), work/("Owner"+part))
        (work/"Init").mkdir()
        for part in PARTS:
            name = "Init/Prelude"+part
            shutil.copyfile(lib/name, work/name)
        env.update(LEAN_PATH=str(work), PATH="")
        records = test(work, env, [p.resolve(strict=True) for p in opt.programs])
        records.update({"Owner.lean": source, "Lean.txt": EXPECTED+b"\n"})
        if opt.sample:
            for key, data in records.items():
                require((root/key).read_bytes() == data, key)
        if opt.export:
            dest = opt.export
            dest.mkdir()
            (dest/"Init").mkdir()
            for stem in ("Owner", "Init/Prelude"):
                for part in PARTS:
                    name = stem + part
                    shutil.copyfile(work/name, dest/name)
            for key, data in records.items():
                (dest/key).write_bytes(data)
    print("PASS 8 family identity checks, independent families stay distinct, both modes and transports")


if __name__ == "__main__":
    main()
