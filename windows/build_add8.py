#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the optional scalar linker, GNU control and the Mathlib add8 driver."""
import argparse
import os
from pathlib import Path

from build import ROOT
from build_scalar_link import build

HERE = ROOT/"tests/uint64/scalar/adder"
NAMES = ("Sum", "Carry")
C_HASH = "f96fa00b637cec8f637c1b21eb3043f050e0ae691e91ea8b3f8eb8bc9a8c7391"


def example(name):
    return "lp_mathlib_Bool_" + ("xor3" if name == "Sum" else "carry")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path, help="new folder")
    p.add_argument("--prefix", default="" if os.name == "nt" else "x86_64-w64-mingw32-")
    p.add_argument("--tools", required=True, type=Path)
    p.add_argument("--compiler", required=True, type=Path)
    p.add_argument("--source", required=True, type=Path, help="Mathlib/Data/Bool/Basic.c")
    a = p.parse_args()
    build(a.out.resolve(), a.prefix, a.tools.resolve(strict=True),
          a.compiler.resolve(strict=True), a.source.resolve(strict=True), exports=NAMES,
          symbol=example, pinned=C_HASH, entry=HERE/"Entry.s", program="Add8", record="ADD8")
