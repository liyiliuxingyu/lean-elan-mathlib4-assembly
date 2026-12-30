#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build and check 201 real proofs using the one-, two- and four-or-more-way reports."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from proof_fixtures import PIN
from proofs import Module, require
from rigid import invoke

MODULE = "Collisions"
LENGTHS = (10, 12, 14, 17, 20, 24, 28, 32, 39, 47)
BINDERS = ("(p : P) (f : P → P → P)", "(f : P → P → P) (p : P)",
           "(p : P) (f : P → P → P) (g : P → P → P)",
           "(f : P → P → P) (g : P → P → P) (p : P)")
PINS = {
    1: (161, "f6603777da81877b368d5de93493b133a7cc67167e1956dcfc9e60311005d579"),
    2: (185, "f24d456ea74de23c0bc29a14991d3dc7c422d593827a05f5408514cd71ab2f84"),
    4: (201, "e5474ee9c243cef4dc83fb1b5f607a04cef799deb71acc765e794ab380b96a15"),
}


def source():
    lines = ["-- SPDX-License-Identifier: Apache-2.0", "module", "prelude",
             "public import Init.Prelude", "@[expose] public section",
             "set_option autoImplicit false", "", "namespace Collisions"]
    for style, head in enumerate(BINDERS):
        for pattern in range(5):
            for n in LENGTHS:
                name = f"test{style}_{pattern}_{n}"
                lines.extend(("", f"theorem {name} (P : Prop) {head} : P :="))
                term = "p"
                for i in range(1, n+1):
                    fn = "g" if style >= 2 and i % 2 else "f"
                    left = right = term
                    if pattern == 1:
                        left = f"({fn} {term} {term})"
                    if pattern == 2:
                        right = f"({fn} {term} {term})"
                    if pattern == 3 and i % 2:
                        left = "p"
                    if pattern == 4 and i % 3:
                        right = "p"
                    lines.append(f"  let b{i} := {fn} {left} {right}")
                    term = f"b{i}"
                lines.append("  " + term)
    lines.extend(("", "theorem other (P Q : Prop) (p : P) (_q : Q) : P := p",
                  "end Collisions", ""))
    return "\n".join(lines).encode("utf-8")


def report(checker, work, env, ways, bad=None):
    p = invoke(checker, work, env, ["--explain", "Collisions.olean", "--all", "--lean-path"])
    checked, digest = PINS[ways]
    if bad is not None:
        require(ways == 4, ways)
        checked -= 1
    rejected = int(bad is not None)
    messages = p.stdout.decode("utf-8").splitlines()
    require(not p.stderr and len(messages) == 202 and p.returncode == int(checked != 201),
            ways, p.returncode, p.stdout[:250], p.stderr[:250])
    require(messages[-1] == f"module\t201\t{checked}\t{201-checked-rejected}\t{rejected}", messages[-1])
    accepted = set()
    names = {f"Collisions.test{s}_{t}_{n}"
             for s in range(4) for t in range(5) for n in LENGTHS} | {"Collisions.other"}
    for line in messages[:-1]:
        state, name, *reason = line.split("\t")
        require(name in names, line)
        names.remove(name)
        if name == bad:
            require([state, *reason] == ["rejected", "proof", "kernel", "-"], line)
        elif state == "checked":
            require(not reason, line)
            accepted.add(name)
        else:
            require(ways != 4 and [state, *reason] == ["unsupported", "proof", "kernel-limit", "-"], line)
    require(not names and len(accepted) == checked, names, len(accepted))
    if bad is None:
        require(hashlib.sha256(p.stdout).hexdigest() == digest, ways, "different report")
    return p.stdout, accepted


def verify(work, tc, checker, previous, pair):
    env = dict(os.environ, ELAN_HOME=str(work/"unused"), LEAN_SYSROOT=str(tc), LEAN_NUM_THREADS="1",
               LEAN_PATH=os.pathsep.join((str(work), str(tc/"lib/lean"))), USERPROFILE=str(work),
               TEMP=str(work), TMP=str(work), TMPDIR=str(work), HOME=str(work))
    lean = tc/"bin"/("lean.exe" if os.name == "nt" else "lean")
    require(subprocess.check_output([lean, "--githash"], cwd=work, env=env, timeout=300).strip() == PIN,
            "use the pinned Lean 4.39 copy")
    src = source()
    require(hashlib.sha256(src).hexdigest() ==
            "4a1236b81de6968b371383dd6843806cf6faab8172710831760861925ae03856", "source changed")
    (work/"Collisions.lean").write_bytes(src)
    target = work/"Collisions.olean"
    subprocess.run([lean, "-j1", "-o", target.name, "Collisions.lean"], cwd=work,
                   env=env, check=True, timeout=1800)
    env["PATH"] = ""
    earlier = set()
    for ways, exe in ((1, previous), (2, pair), (4, checker)):
        if exe is None:
            continue
        original, success = report(exe, work, env, ways)
        require(earlier < success, ways, earlier - success)
        print("4+" if ways == 4 else str(ways), "ways", len(success), "checked of 201")
        earlier = success
    # Keep the original shards untouched outside this temporary directory.
    # Change a real proof pointer to another well-formed proof, one at a time.
    image = Module(target)
    count = 0
    for s in range(4):
        for t in range(5):
            name = f"Collisions.test{s}_{t}_47"
            for good, other in ((False, "Collisions.other"), (True, f"Collisions.test{s}_{t}_12")):
                path, data, pos = image.where(image.value(name) + 16, 8)
                new = struct.pack("<Q", image.body(other))
                require(data[pos:pos+8] != new, name, other)
                try:
                    path.write_bytes(data[:pos] + new + data[pos+8:])
                    report(checker, work, env, 4, None if good else name)
                finally:
                    path.write_bytes(data)
                count += 1
    require(report(checker, work, env, 4)[0] == original, "restored report changed")
    packed = invoke(checker, work, env, ["--pack-library", "--lean-path"], b"Collisions\0")
    require(not packed.returncode and not packed.stderr and packed.stdout, packed.stderr[:200])
    p = invoke(checker, work, dict(env, LEAN_PATH=""),
               ["--explain", "--packed-library"], packed.stdout)
    require(not p.returncode and not p.stderr and p.stdout.endswith(original),
            p.returncode, p.stderr[:250], p.stdout[-200:])
    print("PASS - 201 proofs, 20 wrong and 20 valid replacements, restored and packed")
    require(count == 40, count)
    return original


def export(work, tc, dest, raw):
    dest.mkdir()
    (dest/"Init").mkdir()
    shutil.copyfile(work/"Collisions.lean", dest/"Collisions.lean")
    for suffix in ("", ".server", ".private"):
        name = "Collisions.olean" + suffix
        shutil.copyfile(work/name, dest/name)
        name = "Init/Prelude.olean" + suffix
        shutil.copyfile(tc/"lib/lean"/name, dest/name)
    (dest/"report.tsv").write_bytes(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checker", type=Path)
    parser.add_argument("--toolchain", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--previous", type=Path, help="optional stage 113 checker or a matching stage 114 build with KC_WAYS=1")
    parser.add_argument("--pair", type=Path, help="optional stage 114 build with KC_WAYS=2")
    parser.add_argument("--export", type=Path, help="new cross-platform sample directory")
    args = parser.parse_args()
    tc = args.toolchain.resolve(strict=True)
    scratch = args.scratch.resolve(strict=True)
    if scratch.is_relative_to(tc) or (args.export and args.export.resolve().is_relative_to(tc)):
        parser.error("keep scratch space and exports outside the copied toolchain")
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        work = Path(tmp).resolve()
        raw = verify(work, tc, args.checker.resolve(strict=True),
                     args.previous.resolve(strict=True) if args.previous else None,
                     args.pair.resolve(strict=True) if args.pair else None)
        if args.export:
            export(work, tc, args.export, raw)


if __name__ == "__main__":
    main()
