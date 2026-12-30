#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise the depth guard reached by three real generated UInt proofs."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import tempfile

from proofs import require
from rigid import invoke

ROOT = "Init.Data.UInt.BasicAux"
REPORT = "e65b0a3eac924e4f6ac2d80073175d4a9af83a52e595b7ce0908e4ff6c6680ae"
STREAM = "00bf4218764378e2364e09f992380ab4f14fb1fcf96f56b7be1bf6988f4a1f57"


def test(checker, lib, work):
    loc = ROOT.replace(".", "/") + ".olean"
    env = dict(os.environ, LEAN_PATH=str(lib))
    report = invoke(checker, work, env, ["--explain", lib / loc, "--all", "--lean-path"])
    require(report.returncode == 1 and not report.stderr and
            sha256(report.stdout).hexdigest() == REPORT and
            report.stdout.endswith(b"module\t29\t0\t29\t0\n"),
            "unexpected UInt module result", report.returncode, report.stderr[:180])
    for width in (8, 16, 32):
        name = f"UInt{width}.toUInt64._proof_1"
        row = f"unsupported\t{name}\tproof\tkernel-limit\t-".encode()
        require(report.stdout.splitlines().count(row) == 1, "wrong depth classification", name)
        one = invoke(checker, work, env, ["--explain", lib / loc, name, "--lean-path"])
        require(one.returncode == 1 and one.stdout == b"issue\tproof\tkernel-limit\t-\n"
                and one.stderr == b"lean-v5-check: unsupported or malformed term\n",
                "unexpected individual result", name, one.returncode, one.stdout[:180], one.stderr[:180])
    packed = invoke(checker, work, env, ["--pack-library", "--lean-path"], ROOT.encode() + b"\0")
    require(packed.returncode == 0 and not packed.stderr and
            sha256(packed.stdout).hexdigest() == STREAM, "wrong UInt closure", packed.stderr[:180])
    other = invoke(checker, work, dict(env, LEAN_PATH=""), ["--explain", "--packed-library"], packed.stdout)
    require(other.returncode == 1 and not other.stderr and
            other.stdout == f"unit\t0\t{loc}\n".encode() + report.stdout,
            "packed report differs", other.returncode, other.stderr[:180])
    print("Depth: 3 UInt proof limits, 29 unsupported, 0 rejected, identical packed report")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checker", type=Path)
    parser.add_argument("--lib", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=args.scratch.resolve()) as tmp:
        test(args.checker.resolve(), args.lib.resolve(), Path(tmp))
