#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check sharing of verified declarations within one v5 parent invocation."""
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
DEPTHS = "depth2 depth5 depth7 depth8 depth9 depth10"
NAMES = DEPTHS + " distinct flip mixed repeated specific useSame wrongTarget"
BASELINE = {name: GOOD for name in NAMES.split()}
PREVIOUS = {"depth10": ("unsupported", "proof", "kernel-limit", "-")}


def changed(names, phase, reason, ref):
    return {k: ("unsupported", phase, reason, "Shared."+ref) for k in names.split()}


def controls():
    yield "domain", "swapped", changed("specific useSame flip", "type", "kernel", "domain")
    yield "first", "other", {"distinct": BAD}
    yield "step0", "step1", {
        **changed(DEPTHS, "type", "circular", "step0"),
        **changed("repeated mixed", "proof", "circular", "step0")}
    yield "step5", "step7", {
        **changed("depth5", "type", "circular", "step5"),
        **changed("depth7 depth8 depth9 depth10", "type", "circular", "step6")}
    yield "step7", "wrongTarget", changed("depth7 depth8 depth9 depth10", "type", "kernel", "step7")
    for name in ("wrongTarget", "specific"):
        yield "depth2", name, {
            "depth2": BAD, **changed("repeated mixed", "proof", "kernel", "depth2")}
    yield "depth2", "repeated", changed("repeated depth2 mixed", "proof", "circular", "depth2")
    yield "mixed", "repeated", {"mixed": BAD}
    yield "specific", "wrongTarget", {
        "specific": BAD, **changed("useSame", "proof", "kernel", "specific")}
    yield "useSame", "specific", {}  # equivalent and accepted
    yield "depth7", "wrongTarget", {"depth7": BAD}
    yield "depth10", "wrongTarget", {"depth10": BAD}
    yield "flip", "specific", {"flip": BAD}
    yield "repeated", "mixed", {"repeated": ("unsupported", "proof", "expression", "-")}
    yield "distinct", "wrongTarget", {"distinct": BAD}


def report(checker, work, env, changes=None):
    expected = dict(BASELINE, **(changes or {}))
    p = invoke(checker, work, env, ["--explain", "Shared.olean", "--all", "--lean-path"])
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
        key = item.removeprefix("Shared.")
        require(key not in seen and item == "Shared."+key and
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
    (work/"Shared.lean").write_bytes(Path(__file__).with_name("Shared.lean").read_bytes())
    target = work/"Shared.olean"
    subprocess.run([lean, "-j1", "-o", target.name, "Shared.lean"], cwd=work, env=env,
                   check=True, timeout=1800)
    # Inputs below are interpreted by the standalone assembly tool only.
    env["PATH"] = ""
    original = report(checker, work, env)
    if reference:
        report(reference, work, env, {
            "depth9": ("unsupported", "type", "expression-limit", "Shared.first"),
            "depth10": ("unsupported", "type", "expression-limit", "Shared.step4"),
        })
    if previous:
        report(previous, work, env, PREVIOUS)
    for name in ("depth9", "depth10"):
        p = invoke(checker, work, env, ["--explain", "Shared.olean", "Shared."+name, "--lean-path"])
        require((p.returncode, p.stdout, p.stderr) == (0, b"", b""), name, p.stderr[:250])
    img = Module(target)
    total = 0
    for name, replacement, expected in controls():
        path, data, pos = img.where(img.value("Shared."+name)+16, 8)
        new = struct.pack("<Q", img.body("Shared."+replacement))
        require(data[pos:pos+8] != new, "unchanged control", name, replacement)
        try:
            path.write_bytes(data[:pos]+new+data[pos+8:])
            report(checker, work, env, expected)
        finally:
            path.write_bytes(data)
        total += 1
    require(report(checker, work, env) == original, "different after restoring the module")
    # Replay in a fresh process, without a file path or module search path.
    packed = invoke(checker, work, env, ["--pack-library", "--lean-path"], b"Shared\0")
    require(not packed.returncode and not packed.stderr and packed.stdout, packed.stderr[:300])
    p = invoke(checker, work, dict(env, LEAN_PATH=""),
               ["--explain", "--packed-library"], packed.stdout)
    require(p.returncode == 0 and not p.stderr and p.stdout.endswith(original),
            p.returncode, p.stderr[:300], p.stdout[-400:])
    return original, total


def export_sample(work, tc, dest, report):
    dest.mkdir()
    (dest/"Init").mkdir()
    shutil.copyfile(work/"Shared.lean", dest/"Shared.lean")
    for suffix in ("", ".server", ".private"):
        name = "Shared.olean" + suffix
        shutil.copyfile(work/name, dest/name)
        name = "Init/Prelude.olean" + suffix
        shutil.copyfile(tc/"lib/lean"/name, dest/name)
    (dest/"report.tsv").write_bytes(report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checker", type=Path)
    parser.add_argument("--toolchain", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--reference", type=Path, help="optional stage 101 checker or LC_MAX=0 build")
    parser.add_argument("--previous", type=Path, help="optional stage 106/107 checker or KC_SLOTS=0 build")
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
    print(f"Shared: 13 checked, 0 kernel limits, {total} body changes, restored and packed reports agree")


if __name__ == "__main__":
    main()
