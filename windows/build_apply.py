#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the freestanding x86-64 closure application compiler from assembly."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import audit


def build(out, prefix="", view=None, linker=None):
    root = Path(__file__).resolve().parents[1]
    out = out.resolve()
    out.mkdir(parents=True)
    obj = out / "Apply.o"
    exe = out / "lean-c-apply.exe"

    def run(*command):
        subprocess.run(command, cwd=root, check=True)

    run(prefix+"as", "--64", "--defsym", "WIN64=1", "-I", root, "-o", obj, root/"lean4/lean-c-apply.s")
    if view:
        text = out / "Apply.field64"
        rebuilt = out / "Again.o"
        run(view.resolve(), "dump", obj, text)
        run(view.resolve(), "build", text, rebuilt)
        if rebuilt.read_bytes() != obj.read_bytes():
            raise ValueError("COFF reconstruction")
        obj = rebuilt
    run(prefix+"ld", "-m", "i386pep", "--subsystem", "console:6.1", "--major-os-version", "6",
        "--minor-os-version", "1", "--stack", "33554432,4194304", "--no-insert-timestamp",
        "--dynamicbase", "--nxcompat", "--disable-high-entropy-va", "-s", "-e", "win_start",
        "-o", exe, obj, "-lkernel32", "-lshell32")
    audit.inspect(exe.read_bytes())
    if linker:
        other = out / "Linked.exe"
        run(linker.resolve(), "--entry", "win_start", other, obj)
        if other.read_bytes() != exe.read_bytes():
            raise ValueError("linker mismatch")
    print("PASS", exe.name, hashlib.sha256(exe.read_bytes()).hexdigest())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--prefix", default="")
    p.add_argument("--view", type=Path)
    p.add_argument("--linker", type=Path)
    build(**vars(p.parse_args()))
