#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a separate fixed-layout Windows kit from the verified three-seed bootstrap."""
import argparse
import json
import os
from pathlib import Path
import re
import tempfile

import bootstrap
import elan_rebuild as elan
import lean_rebuild as lean
from tool_images import HEADER, digest, invoke, require

BASE = "8eee38f200bea9570f2477ebd38e3f34029dc1847550fb6a56f9fc3081782294"
ROOT = "Inputs/Lean-Rebuild/Modules/"
LIST = "SHA256SUMS.txt"


def load(path, expected):
    data = path.read_bytes()
    require(digest(data) == expected, path)
    return data


def generate(old, images, fixed, out):
    require(os.name == "nt" and not os.path.lexists(out), "fresh Windows destination required")
    require(not any(out.is_relative_to(p) for p in [old, images, fixed]), "use separate directories")
    baseline = {k: h for h, k in (r.split("  ") for r in load(old/LIST, BASE).decode("ascii").splitlines())}
    source = load(images/"ASSEMBLY.json", lean.FIXED_CATALOG)
    catalog = json.loads(source)
    require(catalog["format"] == "LeanAsm.image64.v1" and len(catalog["files"]) == 12134,
            "unexpected source set")
    require(catalog["native"] == baseline[ROOT+"NATIVE.json"], "different native profile")
    require(lean.hash_path(fixed/"lean-fixed.exe") == lean.FIXED_PACKER, "unexpected lean-fixed.exe")
    load(fixed/"fixed.o", "910d1970c104dfe29c334bb5a0fb2a625a2c3320256418c4fa8ce7b14e87fb1c")
    seed = old/"Seeds"
    for name in bootstrap.SEEDS:
        k = "Seeds/"+name+".exe"
        load(old/k, baseline[k])
    out.mkdir(parents=True)
    inventory = {}

    def write(k, data):
        require(k not in inventory and "\\" not in k and ".." not in k and not k.startswith("/"), k)
        file = out/k
        file.parent.mkdir(exist_ok=True, parents=True)
        with file.open("xb") as stream:
            stream.write(data)
        inventory[k] = digest(data)

    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        work = Path(tmp)
        files = {k[len("Inputs/Elan-Rebuild/"):]: h for k, h in baseline.items()
                 if k.startswith("Inputs/Elan-Rebuild/")}
        files.update(elan.TOOLS)
        meta = lean.profile()
        lean.build_driver(work, lean.EXE, lean.generate(meta, True, True, bootstrap=True, fixed=True),
                          native=True, from_text=True, objects=work/"drv")
        lean.build_driver(work, elan.EXE, elan.generate(files, bootstrap=True, fixed=True),
                          native=True, elan=True, objects=work/"proxy")
        updated = {"windows-lean-pack": fixed/"fixed.o", "driver-lean": work/"drv/driver.o",
                   "driver-elan": work/"proxy/driver.o", "driver-inputs": work/"drv/inputs.o"}
        rows = load(old/"OBJECTS.tsv", baseline["OBJECTS.tsv"]).decode("ascii").splitlines()
        table = [HEADER]
        require(len(rows) == 43 and rows[0] == HEADER, "unexpected object profile")
        for row in rows[1:]:
            key = row.split("\t")[0]
            if key not in updated:
                table.append(row)
                continue
            obj = updated[key]
            asm, back = work/(key+".s"), work/(key+".o")
            raw = obj.read_bytes()
            invoke(seed/"lean-object.exe", "--image", obj, asm)
            content = asm.read_bytes()
            invoke(seed/"lean-assemble.exe", "--expect", digest(raw), asm, back)
            require(back.read_bytes() == raw, key)
            write("Sources/"+key+".s", content)
            table.append("\t".join(map(str, (key, digest(raw), digest(content), len(raw),
                                            len(content), len(content.splitlines())))))
        write("OBJECTS.tsv", ("\n".join(table)+"\n").encode("ascii"))
        programs = load(old/"PROGRAMS.txt", baseline["PROGRAMS.txt"])
        commands = load(old/"Link-Tools.cmd", baseline["Link-Tools.cmd"])
        stamps = {k: h for h, k in (r.split("  ") for r in programs.decode("ascii").splitlines())}
        replacements = {"lean-pack.exe": lean.FIXED_PACKER, lean.EXE: lean.hash_path(work/lean.EXE),
                        elan.EXE: lean.hash_path(work/elan.EXE)}
        for name, h in replacements.items():
            prev = stamps[name].encode("ascii")
            require(commands.count(prev) == programs.count(prev) == 1, name)
            commands = commands.replace(prev, h.encode("ascii"))
            programs = programs.replace(prev, h.encode("ascii"))
        write("Link-Tools.cmd", commands)
        write("PROGRAMS.txt", programs)
    build = (Path(__file__).parent/"Bootstrap.cmd").read_text("ascii")
    require(bootstrap.dos(build) == load(old/"Build.cmd", baseline["Build.cmd"]), "changed entry")
    write("Build.cmd", bootstrap.dos(build.replace("12,326 assembly files", "12,326 fixed-layout assembly files")))
    write("README.txt", (Path(__file__).parent/"Bootstrap-Fixed.txt").read_text("utf-8")
          .replace("\n", "\r\n").encode("utf-8-sig"))
    write(ROOT+"ASSEMBLY.json", source)
    for k, h in sorted(catalog["files"].items()):
        if k.startswith("src/"):
            require(re.fullmatch(r"src/[A-Za-z0-9_.']+\.s", k), k)
            write(ROOT+k, load(images/k, h))
        else:
            require(k.startswith("LICENSES/") and h == baseline[ROOT+k], k)
    require(sum(k.startswith(ROOT+"src/") for k in inventory) == 12120, "missing modules")
    for k, h in sorted(baseline.items()):
        if k not in inventory and not k.startswith(ROOT+"src/"):
            write(k, load(old/k, h))
    require(len(inventory) == len(baseline), "unexpected bootstrap file count")
    require(sum(k.endswith(".s") for k in inventory) == 13153, "wrong assembly count")
    require({k for k in inventory if k.endswith(".exe")} ==
            {"Seeds/"+k+".exe" for k in bootstrap.SEEDS}, "additional executable")
    write(LIST, lean.inventory_bytes(inventory))
    print("Fixed Windows kit", len(inventory), inventory[LIST])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("old", "images", "fixed", "out"):
        parser.add_argument("--"+field, required=True, type=Path)
    args = parser.parse_args()
    generate(*(p.resolve(strict=True) for p in (args.old, args.images, args.fixed)), args.out.resolve())
