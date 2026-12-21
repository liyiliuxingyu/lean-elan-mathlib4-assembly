#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare the same C test driver with Lean 4.19 and the assembly runtime."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PIN = b"6caaee842e9495688c1567e78c0e68dbb96942aa"


def compare(tc, out, cc, repeats, saved, suite="closure"):
    objects = out / "obj"
    strings = suite == "string"
    count = 70402 if strings else 3600
    macro = "ASM_STRINGS" if strings else "ASM_CLOSURE"
    names = ["standalone-memory", "string-core", "utf8", "hash", "nat-arith"] if strings else [
        "standalone-memory", "closure"]
    with TemporaryDirectory(dir=out, prefix=suite+"-") as tmp:
        work = Path(tmp)
        env = dict(os.environ, PATH=str(tc/"bin") + os.pathsep + os.environ["PATH"],
                   LEAN_PATH=str(tc/"lib/lean"), LEAN_SYSROOT=str(tc), HOME=tmp,
                   TEMP=tmp, TMP=tmp, ELAN_HOME=str(work/"private"))

        def run(*args):
            p = subprocess.run(args, cwd=work, env=env, timeout=360, check=True,
                               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
            return p.stdout

        if run(tc/"bin/lean.exe", "--githash").strip() != PIN:
            raise ValueError("Use the official Lean 4.19.0 Windows x64 toolchain")
        base = [cc, "-std=gnu11", "-O2", "-fno-strict-aliasing", "-pthread",
                ROOT/f"lean4/{suite}-oracle.c"]
        stock = work/"stock.exe"
        native = work/"native.exe"
        run(*base, "-I", tc/"include", tc/"bin/libInit_shared.dll", "-o", stock)
        run(*base, "-D"+macro, *(objects/f"lean4-{name}.o" for name in names), objects/"windows-system.o",
            "-lshell32", "-lbcrypt", "-o", native)
        reference = run(stock)
        if len(reference.splitlines()) != count:
            raise ValueError("Unexpected reference output")
        for trial in range(repeats):
            got = run(native)
            if got != reference:
                pairs = enumerate(zip(got.splitlines(), reference.splitlines()), 1)
                line = next((i for i, (a, b) in pairs if a != b), "length or encoding")
                mismatch = (reference.splitlines()[line-1], got.splitlines()[line-1]) if isinstance(line, int) else ""
                raise ValueError(f"Trial {trial+1} differs at {line}: {mismatch}")
        normalized = reference.replace(b"\r\n", b"\n")
        if saved:
            with saved.open("xb") as f:
                f.write(normalized)
        details = "UTF-8 and strings" if strings else "6 concurrent readers, 256 thunks per run"
        print(f"Lean 4.19.0: {count} matching records x {repeats} runs, "
              f"{details}. LF SHA256 {sha256(normalized).hexdigest()}")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT/"build/windows")
    parser.add_argument("--lean419", type=Path, required=True)
    parser.add_argument("--cc", default="gcc", help="MinGW GCC with POSIX threads")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--suite", choices=["closure", "string"], default="closure")
    parser.add_argument("--save", type=Path, help="new reference file with LF line endings")
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("at least one run required")
    compare(args.lean419.resolve(), args.out.resolve(), args.cc, args.runs, args.save, args.suite)
