#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check each stage 108, 110, 114, 117, 124 or 125 gain by its own name in a fresh process."""
import argparse
from collections import Counter
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile

TABLE = Path(__file__).with_name("INFERRED.tsv")
FINGERPRINT = "2c0a5ab60fc6add6314cd47ac0c6fcfca307cc21ac5b7799fadfa0b86cae8121"


def queries(scoped=False, associative=False, history=False, reductions=False, congruence=False):
    table = TABLE.with_name("SCOPED.tsv") if scoped else TABLE
    pin = "6ffa0a1d691806f04524dcd26a2198bec4769d7fdf78b5306f77f48ab675818e" if scoped else FINGERPRINT
    if associative:
        table = TABLE.with_name("ASSOCIATIVE.tsv")
        pin = "223d1ce89528fe41e19bcf0ecb5b1698db26168e95f5a2b03defd98f0961b60e"
    if history:
        table = TABLE.with_name("HISTORY.tsv")
        pin = "e6068a4f9a67f479091850a19cad192fb399483078c68b81821a614e7c1b57b3"
    if reductions:
        table = TABLE.with_name("REDUCTIONS.tsv")
        pin = "fe15d0019aee63539ccbf587daf0b6259791c8431b431af8f52f253d5b0f6da3"
    if congruence:
        table = TABLE.with_name("CONGRUENCE.tsv")
        pin = "b6df409a1006be20f5f1f0dfded69db7931ae17b8859018a4fa004fae6a4e421"
    # Git on Windows can check out a text file with CRLF.
    raw = table.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError("use the gain table matching this script")
    title, *rows = raw.decode("utf-8").splitlines()
    if title != "library\tmodule\tname\tphase\treason\tref":
        raise ValueError(title)
    result = []
    counts = Counter()
    for row in rows:
        lib, module, name, phase, cause, ref = row.split("\t")
        if not re.fullmatch(r"[A-Za-z0-9_']+(?:[.][A-Za-z0-9_']+)*", module):
            raise ValueError(module)
        if phase not in ("type", "proof") or cause != ("inductive" if history else "kernel-limit"):
            raise ValueError(row)
        if history and ref != "Nat.LE.below":
            raise ValueError(row)
        # The renderer uses #0 for a numeric Name component. The lookup
        # parser takes decimal digits. The pinned table has no quoted parts.
        key = re.sub(r"(^|\.)#([0-9]+)(?=\.|$)", r"\1\2", name)
        if any(c in key for c in ('#', '«', '»', '\\')):
            raise ValueError(name)
        counts[lib] += 1
        result.append((module, key))
    groups = ({"LeanSDK": 20, "Mathlib": 26, "batteries": 3} if scoped else
              {"LeanSDK": 194, "Mathlib": 220, "batteries": 16, "importGraph": 1})
    expected_modules = 34 if scoped else 195
    if associative:
        groups = {"LeanSDK": 117, "Mathlib": 87, "batteries": 15}
        expected_modules = 103
    if history:
        groups = {"LeanSDK": 194, "Mathlib": 98, "batteries": 10}
        expected_modules = 71
    if reductions:
        groups = {"LeanSDK": 157, "Mathlib": 90, "batteries": 8, "plausible": 2}
        expected_modules = 91
    if congruence:
        groups = {"LeanSDK": 301, "Mathlib": 739, "batteries": 41}
        expected_modules = 316
    if (len(result) != sum(groups.values()) or len(set(result)) != len(result) or
            len({m for m, _ in result}) != expected_modules or counts != groups):
        raise ValueError(counts)
    return result


def invoke(checker, cwd, env, path, key):
    p = subprocess.run([checker, "--explain", path, key, "--lean-path"],
                       cwd=cwd, env=env, input=b"", capture_output=True, timeout=1800)
    if (p.returncode, p.stdout, p.stderr) == (0, b"", b""):
        return "checked"
    if p.returncode == 1 and p.stderr == b"lean-v5-check: unsupported or malformed term\n":
        line = p.stdout.decode("utf-8").splitlines()
        fields = line[0].split("\t") if len(line) == 1 else []
        if len(fields) == 4 and fields[0] == "issue" and fields[1] in ("type", "proof"):
            return fields[2]
    raise ValueError((checker, path, key, p.returncode, p.stdout[:200], p.stderr[:200]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checker", type=Path, help="trusted lean-v5-check for this host")
    p.add_argument("--lib", type=Path, required=True, help="copied lib/lean including Mathlib and its dependencies")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--associative", action="store_true", help="check the stage 114 table")
    mode.add_argument("--history", action="store_true", help="check the stage 117 table")
    mode.add_argument("--congruence", action="store_true", help="check the stage 125 table")
    mode.add_argument("--reductions", action="store_true", help="check the stage 124 table")
    mode.add_argument("--scoped", action="store_true", help="check the stage 110 table instead of stage 108")
    p.add_argument("--previous", type=Path, help="check the preceding baseline (107, 109, 113, 116, 117 or 124)")
    p.add_argument("--scratch", type=Path, required=True)
    args = p.parse_args()
    checker = args.checker.resolve(strict=True)
    previous = args.previous.resolve(strict=True) if args.previous else None
    root = args.lib.resolve(strict=True)
    scratch = args.scratch.resolve(strict=True)
    if not root.is_dir() or not scratch.is_dir() or scratch.is_relative_to(root):
        p.error("use separate library and scratch directories")
    todo = queries(args.scoped, args.associative, args.history, args.reductions, args.congruence)
    files = {m: root / (m.replace(".", "/") + ".olean") for m, _ in todo}
    for f in files.values():
        if not f.is_file() or not f.resolve().is_relative_to(root):
            p.error("missing or nonlocal module: "+str(f))
    old = Counter()
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        env = dict(os.environ, LEAN_PATH=str(root), PATH="", HOME=tmp, USERPROFILE=tmp,
                   ELAN_HOME=tmp, TEMP=tmp, TMP=tmp, TMPDIR=tmp)
        for i, (mod, name) in enumerate(todo, 1):
            result = invoke(checker, tmp, env, files[mod], name)
            if result != "checked":
                raise ValueError((mod, name, result))
            if previous:
                status = invoke(previous, tmp, env, files[mod], name)
                if args.history:
                    if status != "inductive":
                        raise ValueError(("order baseline", mod, name, status))
                elif status != "kernel-limit" and (args.associative or args.reductions or args.congruence or status != "resolution"):
                    raise ValueError(("baseline", mod, name, status))
                old[status] += 1
            if i % 25 == 0:
                print(f"{i}/{len(todo)}", flush=True)
    if previous:
        print("Previous named results", sorted(old.items()))
    print(f"PASS - {len(todo)} named checks across {len(files)} modules")


if __name__ == "__main__":
    main()
