#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check real split objects for the v5 record rules using generated test modules."""
import argparse
from collections import Counter
import os
from pathlib import Path
import struct
import subprocess
import tempfile

from proof_fixtures import PIN
from proofs import Module, require

def verify(assembly, toolchain, work, export, stem, accepted, blocked, wrong, equivalent, damage):
    prefix = stem+"."
    source = stem+".lean"
    lean = toolchain/"bin"/("lean.exe" if os.name == "nt" else "lean")
    env = dict(os.environ, LEAN_SYSROOT=str(toolchain), HOME=str(work), TEMP=str(work),
               TMP=str(work), TMPDIR=str(work), LEAN_NUM_THREADS="1", ELAN_HOME=str(work/"unused"),
               LEAN_PATH=os.pathsep.join((str(work), str(toolchain/"lib/lean"))))
    revision = subprocess.check_output([lean, "--githash"], env=env, cwd=work, timeout=300)
    require(revision.strip() == PIN, "use a copy of the pinned Lean 4.39 toolchain", revision)
    path = work/(stem+".olean")
    (work/source).write_bytes(Path(__file__).with_name(source).read_bytes())
    subprocess.run([lean, "-j1", "-o", path.name, source], cwd=work,
                   env=env, check=True, timeout=1800)
    # All mutations use disposable files. Only the assembly checker runs below.
    img = Module(path)
    env["PATH"] = ""
    expected = {name: "checked" for name in accepted}
    expected.update(dict.fromkeys(blocked, "unsupported"))
    calls = 0

    def report(changes=None):
        nonlocal calls
        p = subprocess.run([assembly, "--explain", path, "--all", "--lean-path"],
                           input=b"", capture_output=True, cwd=work, env=env, timeout=600)
        calls += 1
        if changes == "invalid":
            require(p.returncode == 2 and not p.stdout and b"bad input" in p.stderr,
                    p.returncode, p.stdout[:80], p.stderr[:120])
            return p.stdout
        require(p.returncode == 1 and not p.stderr, p.returncode, p.stderr[:300])
        # A redirected field can leave the family well-formed but change
        # a declaration's type. For such cases assert every diagnostic
        # column explicitly, including the failing local dependency.
        strict = {k: v for k, v in (changes or {}).items() if isinstance(v, tuple)}
        want = {**expected, **(changes or {}), **{k: v[0] for k, v in strict.items()}}
        lines = p.stdout.decode().splitlines()
        counts = Counter(want.values())
        summary = ["module", str(len(want)), *(str(counts[t]) for t in
                                             ("checked", "unsupported", "rejected"))]
        require(len(lines) == len(want)+1 and lines[-1].split("\t") == summary, lines)
        seen = set()
        for line in lines[:-1]:
            state, name, *reason = line.split("\t")
            key = name.removeprefix(prefix)
            require(name == prefix+key and key not in seen and want.get(key) == state, line)
            seen.add(key)
            if key in strict:
                require((state, *reason) == strict[key], line)
            elif state == "checked":
                require(not reason, line)
            elif state == "rejected":
                require(reason == ["proof", "kernel", "-"], line)
            elif key in blocked:
                require(reason == ["type", "inductive", prefix+blocked[key]], line)
            else:
                require(len(reason) == 3 and reason[1] in ("inductive", "recursor", "constructor"), line)
        require(seen == set(want), seen)
        return p.stdout

    def change(slot, replacement, changes):
        if isinstance(replacement, int):
            replacement = struct.pack("<Q", replacement)
        file, before, offset = img.where(slot, len(replacement))
        end = offset + len(replacement)
        require(before[offset:end] != replacement, "unchanged control", slot)
        try:
            file.write_bytes(before[:offset]+replacement+before[end:])
            report(changes)
        finally:
            file.write_bytes(before)

    original = report()
    for name, other in wrong:
        change(img.value(prefix+name)+16,
               img.body(prefix+other), {name: "rejected"})
    for name, other in equivalent:
        change(img.value(prefix+name)+16, img.body(prefix+other), {})
    before = calls
    damage(img, change)
    require(report() == original, "changed after restoring test files")
    if export is not None:
        # Publish the unaltered Lean output only, with a single direct import.
        # The official and the compact offline SDK store their licenses differently.
        notices = next((d for d in (toolchain/"LICENSES/Lean", toolchain)
                        if (d/"LICENSE").is_file() and (d/"LICENSES").is_file()), None)
        require(notices is not None, "missing Lean license or third-party notices", toolchain)
        data = {source: (work/source).read_bytes(),
                "Lean-LICENSE.txt": (notices/"LICENSE").read_bytes(),
                "Lean-NOTICES.txt": (notices/"LICENSES").read_bytes(), "report.tsv": original}
        for ext in (".olean", ".olean.server", ".olean.private"):
            name = stem+ext
            data[name] = (work/name).read_bytes()
            require(data[name] == img.images[work/name][1], "fixture was modified", name)
            preload = "Init/Prelude"+ext
            data[preload] = (toolchain/"lib/lean"/preload).read_bytes()
        export.mkdir()
        (export/"Init").mkdir()
        for name, content in data.items():
            with (export/name).open("xb") as f:
                f.write(content)
        print("Exported", len(data), "unaltered sample files, notices and results")
    print(f"{stem}: {len(accepted)} checked, {len(blocked)} unsupported shapes, "
          f"{len(wrong)} wrong proofs, {len(equivalent)} equivalent swaps, "
          f"{calls - before - 1} malformed declarations, {calls} reports")


def run(description, stem, accepted, blocked, wrong, equivalent, damage):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("checker", type=Path)
    parser.add_argument("--toolchain", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--out", type=Path, help="new directory for a self-contained proof sample")
    args = parser.parse_args()
    tc = args.toolchain.resolve(strict=True)
    scratch = args.scratch.resolve(strict=True)
    if scratch.is_relative_to(tc):
        parser.error("use scratch space outside the copied toolchain")
    output = args.out.resolve() if args.out else None
    if output and (output.exists() or output.is_relative_to(tc)):
        parser.error("use a new output directory outside the copied toolchain")
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        verify(args.checker.resolve(strict=True), tc, Path(tmp).resolve(), output,
               stem, accepted, blocked, wrong, equivalent, damage)
