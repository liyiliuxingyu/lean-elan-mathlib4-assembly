#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check real split objects for the small natural and record rules."""
import argparse
from collections import Counter
import os
from pathlib import Path
import struct
import subprocess
import tempfile

from proof_fixtures import PIN
from proofs import Module, require

PASS = "z o t bound applyCount applyCell countRec cellRec countBeta cellBeta neutral neutralPoly".split()
WRONG = [("o", "t"), ("z", "o"), ("t", "bound"), ("bound", "z"),
         ("applyCount", "applyCell"), ("neutralPoly", "neutral"),
         ("cellRec", "countRec"), ("countBeta", "cellBeta")]
FAMILIES = [("Count", "mk", ["applyCount", "countRec", "countBeta"]),
            ("Cell", "mk", ["applyCell", "cellRec", "cellBeta"]),
            ("Single", "tip", ["neutral"])]


def verify(assembly, toolchain, work, export):
    lean = toolchain/"bin"/("lean.exe" if os.name == "nt" else "lean")
    env = dict(os.environ, LEAN_SYSROOT=str(toolchain), HOME=str(work), TEMP=str(work),
               TMP=str(work), TMPDIR=str(work), LEAN_NUM_THREADS="1", ELAN_HOME=str(work/"unused"),
               LEAN_PATH=os.pathsep.join((str(work), str(toolchain/"lib/lean"))))
    revision = subprocess.check_output([lean, "--githash"], env=env, cwd=work, timeout=300)
    require(revision.strip() == PIN, "use a copy of the pinned Lean 4.39 toolchain", revision)
    path = work/"SmallNat.olean"
    (work/"SmallNat.lean").write_bytes(Path(__file__).with_name("SmallNat.lean").read_bytes())
    subprocess.run([lean, "-j1", "-o", path.name, "SmallNat.lean"], cwd=work,
                   env=env, check=True, timeout=1800)
    # All mutations use disposable files. Only the assembly checker runs below.
    img = Module(path)
    env["PATH"] = ""
    expected = {name: "checked" for name in PASS}
    expected["over"] = "unsupported"
    calls = 0

    def report(changes=None):
        nonlocal calls
        want = {**expected, **(changes or {})}
        p = subprocess.run([assembly, "--explain", path, "--all", "--lean-path"],
                           input=b"", capture_output=True, cwd=work, env=env, timeout=600)
        calls += 1
        require(p.returncode == 1 and not p.stderr, p.returncode, p.stderr[:300])
        lines = p.stdout.decode().splitlines()
        counts = Counter(want.values())
        summary = ["module", str(len(want)), *(str(counts[t]) for t in
                                             ("checked", "unsupported", "rejected"))]
        require(len(lines) == len(want)+1 and lines[-1].split("\t") == summary, lines)
        seen = set()
        for line in lines[:-1]:
            state, name, *reason = line.split("\t")
            key = name.removeprefix("SmallNat.")
            require(name == "SmallNat."+key and key not in seen and want.get(key) == state, line)
            seen.add(key)
            if state == "checked":
                require(not reason, line)
            elif state == "rejected":
                require(reason == ["proof", "kernel", "-"], line)
            elif key == "over":
                require(reason == ["type", "literal", "-"], line)
            else:
                require(len(reason) == 3 and reason[1] in ("inductive", "recursor"), line)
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
    for name, other in WRONG:
        change(img.value("SmallNat."+name)+16, img.body("SmallNat."+other), {name: "rejected"})
    for family, ctor, affected in FAMILIES:
        root = "SmallNat."+family
        constructor = img.value(root+"."+ctor)
        unsupported = {key: "unsupported" for key in affected}
        change(constructor+48, b"\1", unsupported)       # unsafe constructor
        change(constructor+24, 3, unsupported)           # wrong ordinal
        change(img.value(root)+60, b"\0", unsupported)   # missing structural flag
    require(report() == original, "changed after restoring test files")
    if export is not None:
        # Publish the unaltered Lean output only, with a single direct import.
        # The official and the compact offline SDK store their licenses differently.
        notices = next((d for d in (toolchain/"LICENSES/Lean", toolchain)
                        if (d/"LICENSE").is_file() and (d/"LICENSES").is_file()), None)
        require(notices is not None, "missing Lean license or third-party notices", toolchain)
        data = {"SmallNat.lean": (work/"SmallNat.lean").read_bytes(),
                "Lean-LICENSE.txt": (notices/"LICENSE").read_bytes(),
                "Lean-NOTICES.txt": (notices/"LICENSES").read_bytes(), "report.tsv": original}
        for ext in (".olean", ".olean.server", ".olean.private"):
            name = "SmallNat"+ext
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
    print(f"SmallNat: {len(PASS)} checked, 65 outside the rule, {len(WRONG)} wrong proofs, "
          f"{3*len(FAMILIES)} malformed declarations, {calls} reports")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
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
        verify(args.checker.resolve(strict=True), tc, Path(tmp).resolve(), output)
