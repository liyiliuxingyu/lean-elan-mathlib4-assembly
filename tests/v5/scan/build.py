#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Assemble and link the CRT-free report reader, optionally through .field64."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys


def build(out, prefix="", view=None):
    root = Path(__file__).resolve().parents[3]
    win = os.name == "nt"
    out = out.resolve()
    out.mkdir(parents=True)
    obj = out / "Review.o"
    exe = out / ("lean-proof-scan.exe" if win else "lean-proof-scan")

    def run(*command):
        subprocess.run(command, cwd=root, check=True, timeout=300)

    flags = ["--defsym", "WIN64=1"] if win else []
    run(prefix+"as", "--64", *flags, "-I", root, "-o", obj, root/"lean4/lean-proof-scan.s")
    if view:
        viewer = view.resolve()
        restored = out / "Again.o"
        text = out / "Review.field64"
        run(viewer, "dump", obj, text)
        run(viewer, "build", text, restored)
        if restored.read_bytes() != obj.read_bytes():
            raise ValueError("object round trip failed")
        obj = restored
    if win:
        run(prefix+"ld", "-m", "i386pep", "--subsystem", "console:6.1", "--major-os-version", "6",
            "--minor-os-version", "1", "--stack", "33554432,4194304", "--no-insert-timestamp",
            "--dynamicbase", "--nxcompat", "--disable-high-entropy-va", "-s", "-e", "win_start",
            "-o", exe, obj, "-lkernel32", "-lshell32")
        sys.path.insert(0, str(root/"windows"))
        import audit
        audit.inspect(exe.read_bytes())
    else:
        run(prefix+"ld", "-m", "elf_x86_64", "-static", "--no-undefined", "-e", "_start",
            "--build-id=none", "-s", "-o", exe, obj)
    print("PASS", exe.name, sha256(exe.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    cli.add_argument("--prefix", default="")
    cli.add_argument("--view", type=Path)
    build(**vars(cli.parse_args()))
