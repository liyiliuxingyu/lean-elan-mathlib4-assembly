#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Prepare a trusted platform's three GNU as templates and the unmodified Mathlib object."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent


def prepare(target, basic, assembler, out):
    spec = json.loads((HERE/"expected.json").read_bytes())["example"][target]
    cases = {"Basic.o": basic.read_bytes()}
    entry = (HERE/"Entry.s").read_bytes()
    marker = b"call lp_mathlib_Bool_xor3"
    if entry.count(marker) != 1:
        raise ValueError("one direct call expected")
    sources = {
        "Sum": entry,
        "Carry": entry.replace(marker, b"call lp_mathlib_Bool_carry"),
        "Functions": (HERE/"Functions.s").read_bytes(),
    }
    args = [assembler, "--64"]
    if target == "Windows":
        args += ["--defsym", "WIN64=1"]
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)
        for name, data in sources.items():
            (path/(name+".s")).write_bytes(data)
            subprocess.run([*args, "-o", name + ".o", name + ".s"], cwd=path,
                           check=True, timeout=90, stdin=subprocess.DEVNULL)
            cases[name+".o"] = (path/(name+".o")).read_bytes()
    pins = {"Basic.o": spec["basic"], "Functions.o": spec["template"]}
    pins.update({name+".o": row["object"] for name, row in spec["apps"].items()})
    for name, digest in pins.items():
        if sha256(cases[name]).hexdigest() != digest:
            raise ValueError(f"unexpected {target} input or assembler output: {name}")
    out.mkdir(parents=True)
    for name, data in cases.items():
        with (out/name).open("xb") as f:
            f.write(data)
    print(target, "four verified objects", out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("target", choices=["Windows", "Linux"])
    p.add_argument("basic", type=Path, help="original Clang Mathlib.Data.Bool.Basic object")
    p.add_argument("out", type=Path, help="new target directory")
    p.add_argument("--assembler", default="as", help="GNU as command name or absolute path")
    a = p.parse_args()
    prepare(a.target, a.basic, a.assembler, a.out)
