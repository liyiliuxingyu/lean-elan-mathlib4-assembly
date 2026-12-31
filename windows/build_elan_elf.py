#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build three Elan ELF tools for Windows. Optionally rebuild them from .field64."""
import argparse
from pathlib import Path

from build import ROOT, run, coff
from build_c_u64 import digest, require
from build_reloc import gnu_link

PROGRAMS = {"lean-elan-view.exe": ("elan-view", "reloc-inflate", "pack-sha256"),
            "lean-elfar.exe": ("elfar", "pack-sha256"),
            "lean-link-elan.exe": ("elan-link", "pack-sha256")}
SOURCES = {"elan-view": "linux/lean-reloc.s", "elfar": "linux/lean-elfar.s",
           "elan-link": "linux/lean-link-elan.s",
           "reloc-inflate": "elan/inflate.s", "pack-sha256": "mathlib4/sha256.s"}


def build(folder, prefix, view=None, linker=None):
    folder.mkdir(parents=True)
    for stem, path in SOURCES.items():
        file = ROOT/path
        flags = ["--defsym", "WIN64=1"]
        if stem == "elan-view":
            for key in ("RELOC_Z", "SYMBOL_TEXT", "TABLE_TEXT", "PAYLOAD_TEXT", "FIELD_VIEW", "ELAN_TEXT"):
                flags.extend(["--defsym", key + "=1"])
        if stem in ("reloc-inflate", "pack-sha256"):
            data = ("\n".join(coff(file))+"\n").encode()
            file = folder/(stem+".s")
            file.write_bytes(data)
        run(prefix+"as", "--64", *flags, "-I", ROOT/"mathlib4", "-I", ROOT/"windows",
            "-I", ROOT, "-I", folder, "-o", folder/(stem+".o"), file, cwd=ROOT)
    for app, units in PROGRAMS.items():
        gnu_link(folder, prefix, folder/app, *(folder/(x+".o") for x in units))
    if view and linker:
        src, out = folder/"Sources", folder/"Native"
        src.mkdir()
        out.mkdir()
        for stem in SOURCES:
            obj, asm, new = folder/(stem+".o"), src/(stem+".s"), out/(stem+".o")
            run(view, "dump", obj, asm)
            run(view, "build", asm, new)
            require(obj.read_bytes() == new.read_bytes(), obj)
        for app, units in PROGRAMS.items():
            run(linker, "--expect", digest(folder/app), "win_start", out/app, *(out/(x+".o") for x in units))
            require((folder/app).read_bytes() == (out/app).read_bytes(), app)
    for app in PROGRAMS:
        print("PASS", app, digest(folder/app))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path, help="new folder")
    p.add_argument("--prefix", default="")
    p.add_argument("--view", type=Path, help="lean-fieldview.exe")
    p.add_argument("--linker", type=Path, help="lean-link.exe")
    a = p.parse_args()
    if bool(a.view) != bool(a.linker):
        p.error("--view and --linker must be used together")
    build(a.out.resolve(), a.prefix, a.view and a.view.resolve(strict=True),
          a.linker and a.linker.resolve(strict=True))
