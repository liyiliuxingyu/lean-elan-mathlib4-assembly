#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check two pinned 4.39 modules for new order and reduction proofs with negative controls."""
import argparse
from hashlib import sha256
import os
import re
from pathlib import Path
import shutil
import tempfile

from history import altered, u64
from proofs import Module, require
from rigid import invoke


# Relative file, prior and current report, totals, wrong monomorphic proof.
CASES = [
    ("Init/Prelude.olean",
     "438d51b1af1ef03adb112fc66e8e9b2bb00f264cc17f0e861b5012f8bc59b267",
     "b4d9b462eabe8b95ac73cde304155a77c8bc08d55ce4f7c331f174eca0732989",
     164, 72, 97, "Nat.le_refl"),
    ("Init/Data/Nat/Basic.olean",
     "17a334002c18880d46c9ea4091d0599d3aa5bdfe3a4c28e2832aa3ace3b8dc3a",
     "e26092d0592b217bfe663fbd9ddcb96c2ca9636df6953c752dcd1dd1ff0f0ee0",
     356, 89, 159, "Nat.zero_eq"),
]


REDUCTIONS = [
    (CASES[0][0], CASES[0][2], "1cb952dcf350933f4235b07a77310eb50d2b99d57be7205ce69edc59083c3994",
     164, 97, 109, "Nat.le_refl"),
    (CASES[1][0], CASES[1][2], "6025b491a7ea266b688a1831bcf8a82b26e3d0c3c6f4dfe2a9ba0b3142d001c3",
     356, 159, 180, "Nat.zero_eq"),
]


CONGRUENCE = [
    (CASES[0][0], REDUCTIONS[0][2], "8c993bd4a1f9b217c4fe2d026260cfb89dde787f4f6741cefe3b64f3e25ed155",
     164, 109, 111, "Nat.le_refl"),
    (CASES[1][0], REDUCTIONS[1][2], "4b635eb24ba6e140ecc0e9ddb193de2842effbc365b4b84140f868250728b0b8",
     356, 180, 185, "Nat.zero_eq"),
]


def verify(checker, previous, scratch, lib, case, reductions=False):
    name, old_pin, new_pin, total, before, after, replacement = case
    path = scratch/name
    path.parent.mkdir(parents=True, exist_ok=True)
    for suffix in ("", ".server", ".private"):
        shutil.copyfile(lib/(name+suffix), scratch/(name+suffix))
    env = dict(os.environ, LEAN_PATH=str(lib), PATH="", HOME=str(scratch), USERPROFILE=str(scratch),
               TEMP=str(scratch), TMP=str(scratch), TMPDIR=str(scratch))

    def report(exe, pin, count):
        p = invoke(exe, scratch, env, ["--explain", path, "--all", "--lean-path"])
        require(p.returncode == 1 and not p.stderr and sha256(p.stdout).hexdigest() == pin,
                name, exe, p.returncode, p.stderr[:240], p.stdout[-150:])
        rows = p.stdout.decode().splitlines()
        require(len(rows) == total+1 and
                rows[-1] == f"module\t{total}\t{count}\t{total-count}\t0", rows[-1])
        result = {}
        for row in rows[:-1]:
            state, key, *reason = row.split("\t")
            require(key not in result and state in ("checked", "unsupported"), row)
            result[key] = (state, *reason)
        return result

    prior = report(previous, old_pin, before)
    current = report(checker, new_pin, after)
    require(list(prior) == list(current), name)
    image = Module(path)
    bad = u64(image.body(replacement))
    gains = 0
    for key, actual in current.items():
        if prior[key] == ("checked",):
            require(actual == prior[key], key)
            continue
        if actual != ("checked",):
            continue
        if reductions:
            require(prior[key][2] == "kernel-limit", key, prior[key])
            key = re.sub(r"(^|\.)#([0-9]+)(?=\.|$)", r"\1\2", key)
            require("#" not in key and key in image.info, key)
        else:
            require(prior[key][2:] == ("inductive", "Nat.LE.below"), key, prior[key])
        args = ["--explain", path, key, "--lean-path"]
        p = invoke(checker, scratch, env, args)
        require((p.returncode, p.stdout, p.stderr) == (0, b"", b""), key, p.stdout, p.stderr)
        with altered(image, image.value(key)+16, bad):
            p = invoke(checker, scratch, env, args)
            require(p.returncode == 1 and p.stdout == b"issue\tproof\tkernel\t-\n"
                    and b"rejected by core" in p.stderr, key, p.stdout, p.stderr[:260])
        gains += 1
    require(gains == after-before, gains)
    require(report(checker, new_pin, after) == current, name)
    require(all(f.read_bytes() == data for f, (_, data) in image.images.items()), name)
    print(f"{name} {before} to {after} of {total}, {gains} new named proofs, all wrong bodies rejected")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checker", type=Path)
    for arg in ("lib", "previous", "scratch"):
        parser.add_argument("--"+arg, type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--congruence", action="store_true", help="compare stages 124 and 125")
    mode.add_argument("--reductions", action="store_true", help="compare stages 117 and 124")
    args = parser.parse_args()
    lib = args.lib.resolve(strict=True)
    root = args.scratch.resolve(strict=True)
    if root.is_relative_to(lib):
        parser.error("use scratch space outside the pinned library")
    cases = CONGRUENCE if args.congruence else REDUCTIONS if args.reductions else CASES
    for case in cases:
        with tempfile.TemporaryDirectory(dir=root) as d:
            verify(args.checker.resolve(strict=True), args.previous.resolve(strict=True),
                   Path(d).resolve(), lib, case, args.reductions or args.congruence)
    count = sum(c[5] - c[4] for c in cases)
    print(f"PASS - {count} new named proofs, {count} wrong bodies rejected and restored")
