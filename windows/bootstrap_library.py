#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Upgrade the pinned two-seed Windows reconstruction with typed archive members."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from bootstrap import dos
from bootstrap_repack import HERE, LIST, RUNTIME, digest, invoke, lean, load, require
from tool_images import HEADER

PREVIOUS = "37f66fe46a20c269fc66ccf4b43173252533bd02184e6e0e9691dc417acc4085"
DRIVER = "008b4707c16ed3ca48122069c1e3ac54a48776ba7a053bfc51555ced83abc3f3"
ENGINE = "63d4a013f519bd498525a138649e56a9aaf58e817fae167c6f6d523af60396db"
UNIT = "ad0dfdda9c167215fbf28cb586a17a231b689ab699b6bf253b970bce6d1c31b6"
LINK = "Inputs/Lean-Rebuild/Link-Sources/"


def generate(old, libraries, engine, out):
    require(os.name == "nt" and not os.path.lexists(out), "new Windows destination required")
    require(not any(out.is_relative_to(p) for p in (old, libraries, engine)), "separate output")
    inventory = load(old/LIST, PREVIOUS)
    baseline = {k: h for h, k in (s.split("  ", 1) for s in inventory.decode("ascii").splitlines())}
    runtime = {k[len(RUNTIME):]: h for k, h in baseline.items() if k.startswith(RUNTIME)}
    meta = lean.profile()
    src, outputs, sizes = lean.text_inputs(meta, typed=True)
    manifest = (HERE/"link-reloc.json").read_bytes()
    require(len(baseline) == 14100 and len(src) == 32, "input counts")
    require(lean.hash_path(engine/"lean-library.exe") == ENGINE and
            lean.hash_path(engine/"library.o") == UNIT, "library engine")
    out.mkdir()
    files = {}

    def original(k):
        return load(old/k, baseline[k])

    def write(k, content):
        require(k not in files and lean.safe(k) == k, k)
        dest = out/k
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as f:
            f.write(content)
        files[k] = digest(content)

    write("link-reloc.json", manifest)
    write("MEMBERS.tsv", load(libraries/"MEMBERS.tsv", json.loads(manifest)["members_sha256"]))
    links = []
    for (key, pin), (name, h), n in zip(src.items(), outputs.items(), sizes, strict=True):
        require(key == "Link-Sources/"+name+".s" and "/" not in name, name)
        text = load(libraries/(name+".s"), pin)
        require(text.startswith(b".library ") and b"\n.image64 " not in text and
                b"\n.data64 " not in text, name)
        write(LINK+name+".s", text)
        links.append(f"{n:08x} {h} {name}\n")
    write("Libraries.txt", "".join(links).encode("ascii"))
    for k in ("Seeds/lean-reloc.exe", "Seeds/lean-link.exe"):
        write(k, original(k))
    tool = out/"Seeds/lean-reloc.exe"
    rows = original("OBJECTS.tsv").decode("ascii").splitlines()
    require(len(rows) == 45 and rows[0] == HEADER, "source profile")
    table = [HEADER]
    with TemporaryDirectory(dir=out.parent) as td:
        w = Path(td)
        tables = lean.generate(meta, True, True, bootstrap=True, repack=runtime, typed=True)
        lean.build_driver(w, lean.EXE, tables, native=True, from_text=True, typed=True,
                          objects=w/"Objects")
        require(lean.hash_path(w/lean.EXE) == DRIVER, "library driver")
        replacement = {"driver-lean": w/"Objects/driver.o", "driver-inputs": w/"Objects/inputs.o",
                       "windows-library": engine/"library.o"}
        for line in rows[1:]+["windows-library"]:
            unit = line.split("\t")[0]
            if unit not in replacement:
                table.append(line)
                continue
            obj = replacement.pop(unit)
            body = obj.read_bytes()
            asm, back = w/(unit+".s"), w/(unit+".back")
            invoke(tool, "dump", obj, asm)
            invoke(tool, "build", asm, back)
            listing = asm.read_bytes()
            require(back.read_bytes() == body and listing.startswith(b".reloc64 COFF\n"), unit)
            write("Sources/"+unit+".s", listing)
            table.append("\t".join(map(str, (unit, digest(body), digest(listing), len(body),
                                            len(listing), len(listing.splitlines())))))
        require(not replacement, "incomplete conversion")
    write("OBJECTS.tsv", ("\n".join(table)+"\n").encode())
    cmds = original("Link-Tools.cmd").decode("ascii").replace("\r\n", "\n")
    programs = original("PROGRAMS.txt").decode("ascii").replace("\r\n", "\n")
    prev = dict(s.split("  ")[::-1] for s in programs.splitlines())["LeanRebuild.exe"]
    require(cmds.count(prev) == programs.count(prev) == 1 and cmds.endswith("exit /b 0\n"),
            "previous driver")
    cmds = cmds.replace(prev, DRIVER).removesuffix("exit /b 0\n")
    cmds += (f'echo Linking lean-library\n"%tools%\\lean-link.exe" --expect {ENGINE} win_start '
             '"%dest%\\bin\\lean-library.exe" "%dest%\\obj\\windows-library.o" '
             '"%dest%\\obj\\mathlib4-sha256.o" || exit /b 1\nexit /b 0\n')
    write("Link-Tools.cmd", dos(cmds))
    write("PROGRAMS.txt", dos(programs.replace(prev, DRIVER) + ENGINE+"  lean-library.exe\n"))
    write("README.txt", (HERE/"Bootstrap-Library.txt").read_text("utf-8")
          .replace("\n", "\r\n").encode("utf-8-sig"))
    write("Build.cmd", dos((HERE/"Bootstrap-Library.cmd").read_text("ascii")))
    for k in sorted(set(baseline)-set(files)):
        write(k, original(k))
    require(len(files) == 14104 and sum(k.endswith(".s") for k in files) == 13156, "coverage")
    require({k for k in files if k.endswith(".exe")} ==
            {"Seeds/lean-link.exe", "Seeds/lean-reloc.exe"}, "seeds")
    write(LIST, lean.inventory_bytes(files))
    print("Windows kit", len(files), files[LIST])


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    for key in ("old", "libraries", "engine", "out"):
        ap.add_argument("--"+key, type=Path, required=True)
    a = ap.parse_args()
    generate(a.old.resolve(strict=True), a.libraries.resolve(strict=True),
             a.engine.resolve(strict=True), a.out.resolve())
