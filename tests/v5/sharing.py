#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build and validate a real compacted proof under ordinary and collision-heavy checking."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from history import altered, u64
from proof_fixtures import PIN
from proofs import Module, require
from rigid import invoke

LEVELS = 14
NAMES = {"both", "small", "doubled", "control", "after"}
PARTS = (".olean", ".olean.server", ".olean.private")
MODULE = "Sharing"
MODE = "--with-propext"
EXPECTED = b"'Sharing.doubled' does not depend on any axioms"


def source(depth=LEVELS):
    require(0 <= depth <= LEVELS, "invalid proof depth")
    term = "x"
    for _ in range(depth):
        term = "(both " + term + " " + term + ")"
    template = Path(__file__).with_name("Sharing.lean.in").read_text(encoding="utf8")
    require(template.count("@TERM@") == 1, "proof template")
    return template.replace("@TERM@", term).encode()


def inspect(img):
    """Check the two incoming edges independently in actual .olean images."""
    def tag(addr):
        return img.word(addr) >> 56

    def body(name):
        value = img.body(MODULE + "." + name)
        for _ in range(8):
            if tag(value) != 6:
                return value
            value = img.word(value + 24)
        raise ValueError("unexpected prefix")

    def loc(x):
        path, _, offset = img.where(x, 8)
        return [path.name, offset]

    x = body("doubled")
    control = body("control")
    levels, pairs, graph = [x], [], []
    for i in range(LEVELS, 0, -1):
        require(tag(x) == 5, i)
        apply = img.word(x + 8)
        left = img.word(apply + 16)
        right = img.word(x + 16)
        require(tag(apply) == 5 and left == right, i, "expected shared node")
        graph.append(dict(level=i, parent=loc(x), first=loc(apply + 16), second=loc(x + 16),
                          target=loc(right), pointer=f"0x{right:x}"))
        pairs.append(apply)
        levels.append(right)
        x = right
    require(tag(x) == 0 and len(set(levels)) == LEVELS + 1, "leaf")
    atom = img.word(pairs[0] + 8)
    symbol = img.word(atom + 8)
    require(tag(atom) == 5 and tag(symbol) == 4, "constant")
    bvar = img.word(control + 16)
    require(img.word(bvar + 8) == 3 and img.word(x + 8) == 1, "binder indices")
    value = img.value("Sharing.doubled")
    decl = img.word(img.word(value + 8) + 8)
    require(img.name(decl) == "Sharing.doubled", "declaration name")
    problems = [
        ("bad-right", levels[0]+16, u64(bvar), "kernel", "doubled"),
        ("bad-left", pairs[0]+16, u64(bvar), "kernel", "doubled"),
        ("control-bad", control+16, u64(x), "kernel", "control"),
        ("cross-binder", levels[-2]+16, u64(bvar), "kernel", "small doubled"),
        ("cycle-first", pairs[0]+16, u64(levels[0]), "expression-limit", "doubled"),
        ("cycle-last", levels[-2]+16, u64(levels[0]), "expression-limit", "small doubled"),
        ("cycle-function", levels[5]+8, u64(levels[5]), "expression-limit", "doubled"),
        ("bad-data", levels[-3]+16, u64(0x7fff0000), "expression", "small doubled"),
        ("atom-tag", levels[4]+7, b"\x07", "expression", "doubled"),
        ("bad-arity", levels[1]+6, b"\x03", "expression", "doubled"),
        ("bad-width", levels[3]+4, b"\x21", "expression", "doubled"),
        ("bvar-even", x+8, u64(0), "expression", "after small both control doubled"),
        ("bvar-high", x+8, u64(2**22+1), "expression", "after small both control doubled"),
        ("self", symbol+8, u64(decl), "circular", "small control doubled"),
        ("name-broken", symbol+8, u64(0), "resolution", "small control doubled"),
        ("levels-broken", symbol+16, u64(levels[0]), "arguments", "small control doubled"),
        ("proof-is-type", value+16, u64(img.word(img.word(value+8)+24)), "kernel", "doubled"),
    ]
    return graph, problems


def report(exe, cwd, env, mode, issue=None, targets=""):
    p = invoke(exe, cwd, env, [mode, "Sharing.olean", "--all", "--lean-path"])
    require(not p.stderr and p.returncode == int(bool(issue)), p.returncode, p.stderr[:200], p.stdout[:256])
    *lines, summary = p.stdout.decode().splitlines()
    counts = Counter()
    found = set()
    for line in lines:
        kind, key, *info = line.split("\t")
        name = key.removeprefix("Sharing.")
        require(name in NAMES and key == "Sharing." + name and name not in found, key)
        found.add(name)
        if name not in targets.split():
            require(kind == "checked" and not info, line)
        else:
            require(kind == ("rejected" if issue == "kernel" else "unsupported"), line)
            require(len(info) == 3 and info[1] == issue, line)
            if issue == "environment-limit":
                require(info == ["proof", "environment-limit", "Sharing.both"], line)
        counts[kind] += 1
    require(found == NAMES and set(targets.split()) <= found, found)
    total = [5, counts["checked"], counts["unsupported"], counts["rejected"]]
    if mode == MODE:
        total.append(0)
    require(summary == "module\t" + "\t".join(map(str, total)), summary)
    return p.stdout


def verify(exe, previous, work, env, stress):
    img = Module(work / "Sharing.olean")
    graph, problems = inspect(img)
    packed = invoke(exe, work, env, ["--pack-library", "--lean-path"], b"Sharing\0")
    require(packed.returncode == 0 and not packed.stderr and packed.stdout.startswith(b"L4LIBV01"),
            packed.returncode, packed.stderr[:200])
    exported = {}
    rows = []
    for mode in ("--explain", MODE):
        plain = report(previous, work, env, mode, "environment-limit", "doubled")
        current = report(exe, work, env, mode)
        for candidate in stress:
            require(report(candidate, work, env, mode, "environment-limit", "doubled") == plain,
                    candidate, "stress result")
        for args, data, ctx in [(["--library", "--lean-path"], b"Sharing\0", env),
                                (["--packed-library"], packed.stdout, dict(env, LEAN_PATH=""))]:
            batch = invoke(exe, work, ctx, [mode, *args], data)
            require(batch.returncode == 0 and not batch.stderr and
                    batch.stdout == b"unit\t0\tSharing.olean\n" + current, args, batch.stdout[:200])
        for name in sorted(NAMES):
            named = invoke(exe, work, env, [mode, "Sharing.olean", "Sharing." + name, "--lean-path"])
            require((named.returncode, named.stdout, named.stderr) == (0, b"", b""), name)
        if mode == "--explain":
            exported.update({"Old.tsv": plain, "New.tsv": current})
        for words, address, value, issue, targets in problems:
            with altered(img, address, value):
                result = report(exe, work, env, mode, issue, targets)
                rows.append("\t".join([mode, words, issue, targets, sha256(result).hexdigest()]))
        require(current == report(exe, work, env, mode), "fixture was not restored")
    for path, (_, original) in img.images.items():
        require(path.read_bytes() == original, path)
    exported["Changes.tsv"] = ("mode\tvariant\treason\taffected\tsha256\n" + "\n".join(rows) + "\n").encode()
    exported["Graph.json"] = (json.dumps(graph, sort_keys=True, indent=2) + "\n").encode()
    return exported


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("checker", type=Path)
    cli.add_argument("previous", type=Path)
    cli.add_argument("--stress", nargs=2, type=Path, default=())
    cli.add_argument("--scratch", required=True, type=Path)
    cli.add_argument("--export", type=Path)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--sample", type=Path)
    mode.add_argument("--toolchain", type=Path)
    opt = cli.parse_args()
    root = (opt.toolchain or opt.sample).resolve(strict=True)
    tmp = opt.scratch.resolve(strict=True)
    require(not tmp.is_relative_to(root), "use scratch outside the input")
    with tempfile.TemporaryDirectory(dir=tmp) as fresh:
        work = Path(fresh).resolve()
        (work/"Init").mkdir()
        env = dict(os.environ, HOME=str(work), USERPROFILE=str(work), ELAN_HOME=str(work/"home"),
                   LEAN_NUM_THREADS="1", TMP=str(work), TEMP=str(work), TMPDIR=str(work))
        generated = source()
        (work/"Sharing.lean").write_bytes(generated)
        if opt.toolchain:
            lib = root / "lib/lean"
            cc = root / "bin" / ("lean.exe" if os.name == "nt" else "lean")
            env.update(LEAN_SYSROOT=str(root), LEAN_PATH=str(lib))
            require(PIN in invoke(cc, work, env, ["--version"]).stdout, "unexpected Lean version")
            compiler = subprocess.run([cc, "-j1", "-o", "Sharing.olean", "Sharing.lean"], cwd=work,
                                      stdin=subprocess.DEVNULL, capture_output=True, env=env, timeout=1800)
            require(compiler.returncode == 0 and compiler.stdout.strip() == EXPECTED and not compiler.stderr,
                    compiler.stdout[:260], compiler.stderr[:260])
            oracle = compiler.stdout.strip() + b"\n"
        else:
            lib = root
            require((root/"Sharing.lean").read_bytes() == generated, "wrong fixture")
            oracle = (root/"Lean.txt").read_bytes()
            require(oracle.strip() == EXPECTED, "wrong oracle")
            for part in PARTS:
                shutil.copyfile(root/("Sharing"+part), work/("Sharing"+part))
        for part in PARTS:
            name = "Init/Prelude"+part
            shutil.copyfile(lib/name, work/name)
        env.update(PATH="", LEAN_PATH=str(work))
        results = verify(opt.checker.resolve(strict=True), opt.previous.resolve(strict=True), work, env,
                         [p.resolve(strict=True) for p in opt.stress])
        results["Lean.txt"] = oracle
        if opt.sample:
            for name, data in results.items():
                require((root/name).read_bytes() == data, name)
        if opt.export:
            dest = opt.export
            dest.mkdir()
            (dest/"Init").mkdir()
            (dest/"Sharing.lean").write_bytes(generated)
            for name, data in results.items():
                (dest/name).write_bytes(data)
            for part in PARTS:
                for stem in ("Sharing", "Init/Prelude"):
                    name = stem + part
                    shutil.copyfile(work/name, dest/name)
    print("PASS sharing: 14 levels, 5 checked, 17 mutations in both modes, named, mapped, packed and restored")


if __name__ == "__main__":
    main()
