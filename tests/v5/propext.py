#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise the optional propext rule on a small, pinned Lean 4.39 closure."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from history import altered, u64
from proof_fixtures import PIN
from proofs import Module, require
from rigid import invoke

MODE = "--with-propext"
DIRECT = {"first", "second", "refl"}
EXTRA = {"same", "ext", "wrap", "composed", "swap", "reuse"}
UNSUPPORTED = {"Pretend.shadow", "other", "mixed"}
ITEMS = DIRECT | EXTRA | UNSUPPORTED
DEPS = ("Core", "SizeOf", "Tactics", "Notation", "Coe", "Prelude")
SUFFIXES = ("", ".server", ".private")
CORE = "9e3d3a25640c275d7785b52df5cb40ba0ab774ccab7537fbadfd10d987e4d1c3"
NOTICE = b"lean-v5-check: conditional on propext\n"


def predict(name, conditional):
    if name in DIRECT:
        return "checked", []
    if name in EXTRA and conditional:
        return "conditional-propext", []
    reason = "propext"
    if name == "Pretend.shadow":
        reason = "ExtProof.Pretend.propext"
    elif name == "other" or (conditional and name == "mixed"):
        reason = "ExtProof.aliasExt"
    return "unsupported", ["proof", "axiom", reason]


def parse(data, conditional):
    lines = data.decode().splitlines()
    goal = "module\t12\t3\t3\t0\t6" if conditional else "module\t12\t3\t9\t0"
    require(len(lines) == 13 and lines[-1] == goal, lines[-2:])
    seen = set()
    for row in lines[:-1]:
        verdict, key, *detail = row.split("\t")
        leaf = key.removeprefix("ExtProof.")
        require(leaf in ITEMS and key == "ExtProof."+leaf and leaf not in seen, key)
        require((verdict, detail) == predict(leaf, conditional), row)
        seen.add(leaf)
    require(seen == ITEMS, seen)


def changes(img):
    # Walk just the original, trusted Core.olean fixture. Do not read a mutant.
    q = img.word
    ax = img.value("propext")
    cv = q(ax+8)
    pa = q(cv+24)
    pb = q(pa+24)
    h = q(pb+24)
    prop = q(pa+16)
    iff = q(h+16)
    iff_a = q(iff+8)
    iff_head = q(iff_a+8)
    eq = q(h+24)
    eq_a = q(eq+8)
    eq_type = q(eq_a+8)
    eq_head = q(eq_type+8)
    levels = q(eq_head+16)
    level = q(levels+8)
    ctor_a = q(q(q(img.value("Iff.intro")+8)+24)+24)
    mp = q(ctor_a+24)
    mpr = q(mp+24)
    require(img.name(q(iff_head+8)) == "Iff" and img.name(q(eq_head+8)) == "Eq", "heads")
    yield "unsafe", ax+16, b"\x01"
    yield "axiom-size", ax+4, b"\x10"
    yield "level-parameter", cv+16, u64(levels)
    yield "axiom-type", cv+24, u64(pb)
    yield "implicit-a", pa+40, b"\x00"
    yield "implicit-b", pb+40, b"\x00"
    yield "explicit-h", h+40, b"\x01"
    yield "binder-head", h+7, b"\x06"
    yield "binder-size", pb+4, b"\x28"
    yield "a-domain", pa+16, u64(iff)
    yield "b-domain", pb+16, u64(iff)
    yield "non-prop", prop+8, u64(level)
    yield "hypothesis", h+16, u64(prop)
    yield "missing-iff-arg", h+16, u64(iff_a)
    yield "iff-first", iff_a+16, u64(q(iff+16))
    yield "iff-second", iff+16, u64(q(iff_a+16))
    yield "iff-name", iff_head+8, u64(q(eq_head+8))
    yield "iff-extra-level", iff_head+16, u64(levels)
    yield "iff-no-forward", mp+16, u64(q(mpr+16))
    yield "iff-no-reverse", mpr+16, u64(q(mp+16))
    yield "conclusion", h+24, u64(iff)
    yield "eq-first", eq_a+16, u64(q(eq+16))
    yield "eq-second", eq+16, u64(q(eq_a+16))
    yield "eq-type", eq_type+16, u64(iff)
    yield "eq-name", eq_head+8, u64(q(iff_head+8))
    yield "eq-no-level", eq_head+16, u64(1)
    yield "extra-level", levels+16, u64(levels)
    yield "level-zero", levels+8, u64(1)
    yield "level-succ", level+8, u64(level)
    yield "forged-size", eq_a+4, b"\x18"
    yield "forged-tag", iff_a+7, b"\x04"


def verify(exe, work, env, previous):
    reports = {}
    packed = invoke(exe, work, env, ["--pack-library", "--lean-path"], b"ExtProof\0")
    require(not packed.returncode and not packed.stderr and packed.stdout.startswith(b"L4LIBV01"),
            "pack error", packed.stderr[:100])
    sealed = dict(env, LEAN_PATH="")
    for flag in ("--explain", MODE):
        opt = flag == MODE
        args = [flag, "ExtProof.olean", "--all", "--lean-path"]
        r = invoke(exe, work, env, args)
        require(r.returncode == 1 and not r.stderr, "all", r.returncode, r.stderr[:180])
        parse(r.stdout, opt)
        reports["Conditional.tsv" if opt else "Strict.tsv"] = r.stdout
        if previous and not opt:
            p = invoke(previous, work, env, args)
            require((p.returncode, p.stdout, p.stderr) == (1, r.stdout, b""), "default changed")
        for vals, data, ctx in [(["--packed-library"], packed.stdout, sealed),
                                (["--library", "--lean-path"], b"ExtProof\0", env)]:
            p = invoke(exe, work, ctx, [flag, *vals], data)
            require((p.returncode, p.stderr) == (1, b"") and
                    p.stdout == b"unit\t0\tExtProof.olean\n"+r.stdout, vals, p.stderr[:140])
        for key in sorted(ITEMS):
            state, detail = predict(key, opt)
            p = invoke(exe, work, env, [flag, "ExtProof.olean", "ExtProof."+key, "--lean-path"])
            if state == "conditional-propext":
                require((p.returncode, p.stdout, p.stderr) == (4, b"", NOTICE), key, p)
            elif state == "checked":
                require((p.returncode, p.stdout, p.stderr) == (0, b"", b""), key, p)
            else:
                msg = ("issue\t"+"\t".join(detail)+"\n").encode()
                require(p.returncode == 1 and p.stdout == msg and b"unsupported" in p.stderr, key, p)
    p = invoke(exe, work, env, [MODE, "--pack-library", "--lean-path"], b"ExtProof\0")
    require(p.returncode == 2 and not p.stdout, "optional pack accepted", p.returncode)
    p = invoke(exe, work, env, [MODE, "Init/Core.olean", "propext", "--lean-path"])
    require(p.returncode == 1 and b"declaration" in p.stdout, "axiom accepted as a theorem")
    core = work/"Init/Core.olean"
    require(hashlib.sha256(core.read_bytes()).hexdigest() == CORE, "expected pinned Init.Core")
    img = Module(core)
    seen = set()
    command = [MODE, "ExtProof.olean", "ExtProof.ext", "--lean-path"]
    for key, addr, value in changes(img):
        require(key not in seen, key)
        seen.add(key)
        with altered(img, addr, value):
            p = invoke(exe, work, env, command)
            require(p.returncode in (1, 2) and NOTICE not in p.stderr and b"conditional" not in p.stdout,
                    "bad or accepted variant", key, p.returncode, p.stdout[:144], p.stderr[:160])
    require(len(seen) == 31 and hashlib.sha256(core.read_bytes()).hexdigest() == CORE, "restore")
    # Genuine conditional proofs of other statements cannot prove this one.
    img = Module(work/"ExtProof.olean")
    for src in ("same", "swap", "refl", "first", "composed", "second"):
        with altered(img, img.value("ExtProof.ext")+16, u64(img.body("ExtProof."+src))):
            p = invoke(exe, work, env, command)
            require(p.returncode == 1 and b"rejected by core" in p.stderr, src, p)
    # The remaining swaps introduce a real self-reference, possibly under And.
    for src in ("reuse", "wrap"):
        with altered(img, img.value("ExtProof.ext")+16, u64(img.body("ExtProof."+src))):
            p = invoke(exe, work, env, command)
            require(p.returncode == 1 and p.stdout == b"issue\tproof\tcircular\tExtProof.ext\n", src, p)
    # Same proposition, different terms. Follow the body, never the root name.
    for target, replacement, expected in (("same", "refl", 0), ("refl", "same", 4)):
        with altered(img, img.value("ExtProof."+target)+16, u64(img.body("ExtProof."+replacement))):
            p = invoke(exe, work, env, [MODE, "ExtProof.olean", "ExtProof."+target, "--lean-path"])
            require((p.returncode, p.stdout, p.stderr) ==
                    (expected, b"", NOTICE if expected else b""), target, p)
    p = invoke(exe, work, env, command)
    require((p.returncode, p.stdout, p.stderr) == (4, b"", NOTICE), "restored", p)
    return reports


def main():
    arguments = argparse.ArgumentParser(description=__doc__)
    arguments.add_argument("checker", type=Path)
    arguments.add_argument("--previous", type=Path)
    source = arguments.add_mutually_exclusive_group(required=True)
    source.add_argument("--toolchain", type=Path)
    source.add_argument("--sample", type=Path)
    arguments.add_argument("--scratch", type=Path, required=True)
    arguments.add_argument("--export", type=Path)
    args = arguments.parse_args()
    root = (args.toolchain or args.sample).resolve(strict=True)
    with tempfile.TemporaryDirectory(dir=args.scratch) as folder:
        work = Path(folder).resolve(strict=True)
        lib = root/"lib/lean" if args.toolchain else root
        env = dict(os.environ, LEAN_PATH=os.pathsep.join((str(work), str(lib))),
                   LEAN_SYSROOT=str(root), ELAN_HOME=str(work/"unused"), LEAN_NUM_THREADS="1",
                   TEMP=str(work), TMP=str(work), TMPDIR=str(work), HOME=str(work))
        data = Path(__file__).with_name("ExtProof.lean").read_bytes().replace(b"\r\n", b"\n")
        (work/"ExtProof.lean").write_bytes(data)
        if args.toolchain:
            lean = root/"bin"/("lean.exe" if os.name == "nt" else "lean")
            require(subprocess.check_output([lean, "--githash"], cwd=work, env=env,
                                            timeout=300).strip() == PIN, "use Lean 4.39")
            subprocess.run([lean, "-j1", "-o", "ExtProof.olean", "ExtProof.lean"], cwd=work,
                           env=env, check=True, timeout=1800)
        else:
            require((root/"ExtProof.lean").read_bytes().replace(b"\r\n", b"\n") == data,
                    "different Lean test")
            for tag in SUFFIXES:
                shutil.copyfile(root/("ExtProof.olean"+tag), work/("ExtProof.olean"+tag))
        (work/"Init").mkdir()
        for name in DEPS:
            for suffix in SUFFIXES:
                rel = "Init/"+name+".olean"+suffix
                shutil.copyfile(lib/rel, work/rel)
        env.update(PATH="", LEAN_PATH=str(work))
        reports = verify(args.checker.resolve(strict=True), work, env,
                         args.previous.resolve(strict=True) if args.previous else None)
        if args.sample:
            for name, output in reports.items():
                require((root/name).read_bytes() == output, name)
        if args.export:
            dest = args.export
            dest.mkdir()
            (dest/"Init").mkdir()
            for name, output in reports.items():
                (dest/name).write_bytes(output)
            (dest/"ExtProof.lean").write_bytes(data)
            for path in work.rglob("*.olean*"):
                shutil.copyfile(path, dest/path.relative_to(work))
    print("PASS - 3 strict, 6 conditional, 3 unsupported, 31 structural negatives, "
          "6 wrong proofs rejected, 2 cycles, 2 valid swaps, direct and packed results agree")


if __name__ == "__main__":
    main()
