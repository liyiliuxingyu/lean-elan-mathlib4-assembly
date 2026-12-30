#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare real Nat theorems, then verify wrong bodies fail on scratch copies."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import struct
import tempfile

from proofs import Module, require
from rigid import invoke

ROOT = Path("Init/Data/Nat/Basic.olean")
CONGRUENCE = "4b635eb24ba6e140ecc0e9ddb193de2842effbc365b4b84140f868250728b0b8"
REDUCTIONS = "6025b491a7ea266b688a1831bcf8a82b26e3d0c3c6f4dfe2a9ba0b3142d001c3"
PRIOR = "ac177a4fb12adc53cd1e48dc529e4effaf97990b3d077ff4bbcb94076af8304e"
HISTORY = "e26092d0592b217bfe663fbd9ddcb96c2ca9636df6953c752dcd1dd1ff0f0ee0"
CURRENT = "17a334002c18880d46c9ea4091d0599d3aa5bdfe3a4c28e2832aa3ace3b8dc3a"
GAINS = {"Nat.not_add_one_le_zero", "Nat.succ_add", "Nat.add_assoc", "Nat.add_comm",
         "Nat.sub_self", "Nat.add_one_add_one_ne_one", "Nat.zero_mul", "Nat.le_add_left",
         "_private.Init.Data.Nat.Basic.#0.Nat.add_sub_add_right._simp_1_1"}


def report(checker, work, lib, env, pin):
    result = invoke(checker, work, env, ["--explain", lib/ROOT, "--all", "--lean-path"])
    require(result.returncode == 1 and not result.stderr and
            sha256(result.stdout).hexdigest() in ((CURRENT, HISTORY, REDUCTIONS, CONGRUENCE) if pin == CURRENT else (pin,)),
            "unexpected Init.Data.Nat.Basic report", result.returncode, result.stderr[:200],
            result.stdout[-150:])
    lines = result.stdout.decode().splitlines()
    count = {PRIOR: 80, CURRENT: 89, HISTORY: 159, REDUCTIONS: 180, CONGRUENCE: 185}[sha256(result.stdout).hexdigest()]
    require(lines[-1] == f"module\t356\t{count}\t{356-count}\t0", lines[-1])
    seen = set()
    for row in lines[:-1]:
        state, name, *reason = row.split("\t")
        if state == "checked":
            require(not reason and name not in seen, row)
            seen.add(name)
        else:
            require(state == "unsupported", row)
            if name in GAINS:
                require(reason[:2] == ["proof", "kernel-limit"], row)
    require(len(seen) == count, len(seen))
    return seen


def verify(checker, previous, lib, work):
    env = dict(os.environ, LEAN_PATH=str(lib), PATH="", HOME=str(work), USERPROFILE=str(work),
               TEMP=str(work), TMP=str(work), TMPDIR=str(work))
    accepted = report(checker, work, lib, env, CURRENT)
    require(GAINS <= accepted, "missing Nat theorem")
    if previous is not None:
        baseline = report(previous, work, lib, env, PRIOR)
        require(not (baseline - accepted) and GAINS <= accepted - baseline, "different gain set")

    image = Module(lib/ROOT)
    for i, rendered in enumerate(sorted(GAINS)):
        name = rendered.replace(".#0.", ".0.")
        cli = ["--explain", lib/ROOT, name, "--lean-path"]
        p = invoke(checker, work, env, cli)
        require((p.returncode, p.stdout, p.stderr) == (0, b"", b""), name, p.stdout, p.stderr)

        # Substitute one body on an isolated copy. Keep the type, name,
        # imports, and every byte of the original library unchanged.
        replacement = "Nat.zero_eq"
        other = struct.pack("<Q", image.body(replacement))
        shard, original, pos = image.where(image.value(name)+16, 8)
        require(original[pos:pos+8] != other, name)
        target = work/str(i)/ROOT
        target.parent.mkdir(parents=True)
        for f, (_, data) in image.images.items():
            if f == shard:
                data = data[:pos] + other + data[pos+8:]
            with (target.parent/f.name).open("xb") as out:
                out.write(data)
        cli[1] = target
        p = invoke(checker, work, env, cli)
        require(p.returncode == 1 and p.stdout == b"issue\tproof\tkernel\t-\n"
                and b"rejected" in p.stderr, name, replacement, p.returncode, p.stdout, p.stderr)

    require(all(f.read_bytes() == data for f, (_, data) in image.images.items()), "module changed")
    require(report(checker, work, lib, env, CURRENT) == accepted, "different final report")
    print(f"PASS - Init.Data.Nat.Basic, {len(accepted)} of 356, 9 named checks, 9 wrong bodies rejected")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checker", type=Path)
    p.add_argument("--lib", type=Path, required=True, help="lib/lean or the extracted examples directory")
    p.add_argument("--previous", type=Path)
    p.add_argument("--scratch", type=Path, required=True)
    a = p.parse_args()
    lib = a.lib.resolve(strict=True)
    scratch = a.scratch.resolve(strict=True)
    if scratch.is_relative_to(lib):
        p.error("use scratch space outside the input library")
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        verify(a.checker.resolve(strict=True),
               a.previous.resolve(strict=True) if a.previous else None, lib, Path(tmp))


if __name__ == "__main__":
    main()
