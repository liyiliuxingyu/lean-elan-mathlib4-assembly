#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check reuse of open terms and the dependent context bound in real Lean 4.39 modules."""
import argparse
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from proof_fixtures import PIN
from proofs import Module, require
from rigid import invoke

GOOD = ("checked",)
BAD = ("rejected", "proof", "kernel", "-")
LIMIT = ("unsupported", "proof", "kernel-limit", "-")
FIRST = "small edge branch chain keep"
FOUR = "wide four"
FIVE = "plain far farDeep"
NAMES = FIRST + " " + FOUR + " " + FIVE + " other"
BASELINE = {name: GOOD for name in NAMES.split()}
BASELINE.update(far=LIMIT, farDeep=LIMIT)
PREVIOUS = {key: LIMIT for key in "branch chain wide four".split()}


def controls():
    # Mismatched types must fail even if the original body hit a limit.
    for name in (FIRST + " " + FOUR + " " + FIVE).split():
        yield name, "other", {name: BAD}
    # Swap a body with a valid proof from the same telescope.
    for name, replacement in [("branch", "keep"), ("keep", "chain"),
                              ("edge", "branch"), ("wide", "four")]:
        yield name, replacement, {}
    for deep in ("far", "farDeep"):
        yield deep, "plain", {deep: GOOD}
        yield "plain", deep, {"plain": LIMIT}


def report(checker, work, env, changes=None):
    expected = dict(BASELINE, **(changes or {}))
    p = invoke(checker, work, env, ["--explain", "Scoped.olean", "--all", "--lean-path"])
    counts = [sum(row[0] == key for row in expected.values())
              for key in ("checked", "unsupported", "rejected")]
    require(not p.stderr and p.returncode == int(any(counts[1:])),
            p.returncode, p.stderr[:300], p.stdout[:250])
    lines = p.stdout.decode().splitlines()
    require(len(lines) == len(expected)+1, lines)
    require(lines[-1].split("\t") == ["module", str(len(expected)), *map(str, counts)], lines[-1])
    seen = set()
    for line in lines[:-1]:
        state, item, *why = line.split("\t")
        key = item.removeprefix("Scoped.")
        require(key not in seen and item == "Scoped."+key and
                expected.get(key) == (state, *why), line, expected.get(key))
        seen.add(key)
    require(seen == expected.keys(), seen)
    return p.stdout


def verify(checker, tc, work, reference, previous):
    env = dict(os.environ, ELAN_HOME=str(work/"unused"), LEAN_SYSROOT=str(tc),
               LEAN_PATH=os.pathsep.join((str(work), str(tc/"lib/lean"))), LEAN_NUM_THREADS="1",
               TEMP=str(work), TMP=str(work), TMPDIR=str(work), HOME=str(work))
    lean = tc/"bin"/("lean.exe" if os.name == "nt" else "lean")
    require(subprocess.check_output([lean, "--githash"], cwd=work, env=env, timeout=300).strip() == PIN,
            "use a copy of the pinned Lean 4.39 toolchain")
    (work/"Scoped.lean").write_bytes(Path(__file__).with_name("Scoped.lean").read_bytes())
    target = work/"Scoped.olean"
    subprocess.run([lean, "-j1", "-o", target.name, "Scoped.lean"], cwd=work, env=env,
                   check=True, timeout=1800)
    # Inputs below are interpreted by the standalone assembly tool only.
    env["PATH"] = ""
    original = report(checker, work, env)
    if reference:
        report(reference, work, env, {"far": GOOD, "farDeep": GOOD})
    if previous:
        report(previous, work, env, PREVIOUS)
    for name in ("branch", "chain", "wide", "four"):
        p = invoke(checker, work, env, ["--explain", "Scoped.olean", "Scoped."+name, "--lean-path"])
        require((p.returncode, p.stdout, p.stderr) == (0, b"", b""), name, p.stderr[:250])
    img = Module(target)
    total = 0
    for name, replacement, expected in controls():
        path, data, pos = img.where(img.value("Scoped."+name)+16, 8)
        new = struct.pack("<Q", img.body("Scoped."+replacement))
        require(data[pos:pos+8] != new, "unchanged control", name, replacement)
        try:
            path.write_bytes(data[:pos]+new+data[pos+8:])
            report(checker, work, env, expected)
        finally:
            path.write_bytes(data)
        total += 1
    require(report(checker, work, env) == original, "different after restoring the module")
    # Replay in a fresh process, without a file path or module search path.
    packed = invoke(checker, work, env, ["--pack-library", "--lean-path"], b"Scoped\0")
    require(not packed.returncode and not packed.stderr and packed.stdout, packed.stderr[:300])
    p = invoke(checker, work, dict(env, LEAN_PATH=""),
               ["--explain", "--packed-library"], packed.stdout)
    require(p.returncode == 1 and not p.stderr and p.stdout.endswith(original),
            p.returncode, p.stderr[:300], p.stdout[-400:])
    return original, total


def export_sample(work, tc, dest, report):
    dest.mkdir()
    (dest/"Init").mkdir()
    shutil.copyfile(work/"Scoped.lean", dest/"Scoped.lean")
    for suffix in ("", ".server", ".private"):
        name = "Scoped.olean" + suffix
        shutil.copyfile(work/name, dest/name)
        name = "Init/Prelude.olean" + suffix
        shutil.copyfile(tc/"lib/lean"/name, dest/name)
    (dest/"report.tsv").write_bytes(report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checker", type=Path)
    parser.add_argument("--toolchain", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--reference", type=Path, help="optional high-budget reference for all eleven proofs")
    parser.add_argument("--previous", type=Path, help="optional stage 109 checker or KO_SLOTS=0 build")
    parser.add_argument("--export", type=Path, help="new directory for the unmodified cross-platform sample")
    args = parser.parse_args()
    tc = args.toolchain.resolve(strict=True)
    scratch = args.scratch.resolve(strict=True)
    if scratch.is_relative_to(tc):
        parser.error("use scratch space outside the copied toolchain")
    if args.export and args.export.resolve().is_relative_to(tc):
        parser.error("keep exports outside the copied toolchain")
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        work = Path(tmp).resolve()
        original, total = verify(args.checker.resolve(strict=True), tc, work,
                                 args.reference.resolve(strict=True) if args.reference else None,
                                 args.previous.resolve(strict=True) if args.previous else None)
        if args.export:
            export_sample(work, tc, args.export, original)
    print(f"Scoped: 9 checked, 2 kernel limits, {total} body changes, restored and packed reports agree")


if __name__ == "__main__":
    main()
