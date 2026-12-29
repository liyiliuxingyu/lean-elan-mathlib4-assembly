#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check repeated rigid universe checks and the per-root reference bound on real v5 modules."""
import argparse
import os
from pathlib import Path
import struct
import subprocess
import tempfile

from proof_fixtures import PIN
from proofs import Module, require

GOOD = ("checked",)
BAD = ("rejected", "proof", "kernel", "-")
LIMIT = ("unsupported", "type", "reference-limit", "Rigid.link0")
NAMES = ("both same long wrongTarget limitOk generic order afterShort copiedAgain over copied").split()
BASELINE = {name: LIMIT if name in ("over", "afterShort") else GOOD for name in NAMES}


def changed(names, phase, reason, ref):
    return {k: ("unsupported", phase, reason, "Rigid."+ref) for k in names.split()}


def controls():
    # A caller with equal actual levels does not excuse a universally
    # ill-typed generic body. Neither the type nor the argument count changes.
    yield "sortA", "sortB", changed("generic order", "type", "kernel", "sortA")
    yield "same", "wrongTarget", {"same": BAD, **changed("copied copiedAgain", "proof", "kernel", "same")}
    yield "same", "copied", changed("same copied copiedAgain", "proof", "circular", "same")
    yield "copied", "wrongTarget", {"copied": BAD}
    yield "identity", "wrap", changed("both same copied copiedAgain", "type", "circular", "identity")
    yield "link0", "link1", changed("long limitOk afterShort", "type", "circular", "link0")
    yield "link14", "link15", changed("long limitOk afterShort over", "type", "circular", "link14")
    yield "link0", "wrongTarget", changed("long limitOk afterShort", "type", "kernel", "link0")
    # Shortening the chain by one makes both boundary examples succeed.
    yield "link1", "link0", {"afterShort": GOOD, "over": GOOD}
    yield "link5", "link11", changed("long limitOk afterShort over", "type", "circular", "link10")
    yield "link31", "link14", {"afterShort": GOOD, "over": GOOD}
    yield "limitOk", "wrongTarget", {"limitOk": BAD}
    yield "over", "same", {}  # the type reaches the reference bound before the proof
    yield "long", "wrongTarget", {"long": BAD}
    yield "both", "same", {"both": BAD}
    yield "order", "generic", {"order": BAD}
    yield "generic", "order", {"generic": ("unsupported", "proof", "expression", "-")}
    yield "wrap", "identity", {}  # a definitionally equal body


def invoke(checker, work, env, args, data=b""):
    return subprocess.run([checker, *args], cwd=work, env=env, input=data,
                          capture_output=True, timeout=900)


def report(checker, work, env, changes=None):
    expected = dict(BASELINE, **(changes or {}))
    p = invoke(checker, work, env, ["--explain", "Rigid.olean", "--all", "--lean-path"])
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
        key = item.removeprefix("Rigid.")
        require(key not in seen and item == "Rigid."+key and
                expected.get(key) == (state, *why), line, expected.get(key))
        seen.add(key)
    require(seen == expected.keys(), seen)
    return p.stdout


def verify(checker, tc, work, reference):
    env = dict(os.environ, ELAN_HOME=str(work/"unused"), LEAN_SYSROOT=str(tc),
               LEAN_PATH=os.pathsep.join((str(work), str(tc/"lib/lean"))), LEAN_NUM_THREADS="1",
               TEMP=str(work), TMP=str(work), TMPDIR=str(work), HOME=str(work))
    lean = tc/"bin"/("lean.exe" if os.name == "nt" else "lean")
    require(subprocess.check_output([lean, "--githash"], cwd=work, env=env, timeout=300).strip() == PIN,
            "use a copy of the pinned Lean 4.39 toolchain")
    (work/"Rigid.lean").write_bytes(Path(__file__).with_name("Rigid.lean").read_bytes())
    target = work/"Rigid.olean"
    subprocess.run([lean, "-j1", "-o", target.name, "Rigid.lean"], cwd=work, env=env,
                   check=True, timeout=1800)
    # Inputs below are interpreted by the standalone assembly tool only.
    env["PATH"] = ""
    original = report(checker, work, env)
    if reference:
        report(reference, work, env, {
            "limitOk": ("unsupported", "type", "expression-limit", "Rigid.link0"),
            "long": ("unsupported", "type", "expression-limit", "Rigid.link3"),
        })
    img = Module(target)
    total = 0
    for name, replacement, expected in controls():
        path, data, pos = img.where(img.value("Rigid."+name)+16, 8)
        new = struct.pack("<Q", img.body("Rigid."+replacement))
        require(data[pos:pos+8] != new, "unchanged control", name, replacement)
        try:
            path.write_bytes(data[:pos]+new+data[pos+8:])
            report(checker, work, env, expected)
        finally:
            path.write_bytes(data)
        total += 1
    require(report(checker, work, env) == original, "different after restoring the module")
    # Replay in a fresh process, without a file path or module search path.
    packed = invoke(checker, work, env, ["--pack-library", "--lean-path"], b"Rigid\0")
    require(not packed.returncode and not packed.stderr and packed.stdout, packed.stderr[:300])
    p = invoke(checker, work, dict(env, LEAN_PATH=""),
               ["--explain", "--packed-library"], packed.stdout)
    require(p.returncode == 1 and not p.stderr and p.stdout.endswith(original),
            p.returncode, p.stderr[:300], p.stdout[-400:])
    print(f"Rigid: 9 checked, 2 depth limits, {total} body changes, restored and packed reports agree")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checker", type=Path)
    parser.add_argument("--toolchain", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--reference", type=Path, help="optional stage 100 checker")
    args = parser.parse_args()
    tc = args.toolchain.resolve(strict=True)
    scratch = args.scratch.resolve(strict=True)
    if scratch.is_relative_to(tc):
        parser.error("use scratch space outside the copied toolchain")
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        verify(args.checker.resolve(strict=True), tc, Path(tmp).resolve(),
               args.reference.resolve(strict=True) if args.reference else None)


if __name__ == "__main__":
    main()
