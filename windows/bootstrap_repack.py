#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Make the Windows standalone two-seed kit. No prebuilt target programs are packaged."""
import argparse
import json
import os
from pathlib import Path
import re
import tempfile

from bootstrap import dos
from bootstrap_fixed import BASE, LIST, ROOT, load
import elan_rebuild as elan
import lean_rebuild as lean
from tool_images import HEADER, digest, invoke, require

TOOLS = {
    "repack.o": "ffae4d3e0856804e153f6a57332f3767c9de56b8dbf8997e259433a7db29a408",
    "reloc.o": "9dd11582c6ab69bc7a0c262371a93015ca4a52b5688d959913db54ab941aac1f",
    "verify.o": "18ba20c291682bc982cf399bf415dd037e69ad8867c54173468e97aeabf1d703",
    "lean-reloc.exe": "9acf49d6da7e40ca9631851bfbcadec983e7964ce12580e4a4f5e8459bc9b3fa",
    "VerifyAssembly.exe": "19217e4527ff67bbf9b86b725e095509a916d19fe5f80f49c1e41ec1d33eb969"
}
RUNTIME = "Inputs/Lean-Rebuild/" + lean.RUNTIME + "/"
ELAN = "Inputs/Elan-Rebuild/" + elan.IMAGES + "/"
HERE = Path(__file__).resolve().parent


def support(root, pin):
    files = {p.relative_to(root).as_posix(): lean.hash_path(p)
             for p in root.rglob("*") if p.is_file()}
    require(digest(lean.inventory_bytes(files)) == pin, root)
    return files


def scripts(old, baseline, replacements):
    def original(key):
        return load(old/key, baseline[key]).decode("ascii").replace("\r\n", "\n")

    programs = original("PROGRAMS.txt")
    commands = original("Link-Tools.cmd")
    stamps = {k: h for h, k in (r.split("  ") for r in programs.splitlines())}
    require(len(stamps) == 7 and commands.endswith("exit /b 0\n"), "initial link plan")
    for name, h in replacements.items():
        prev = stamps[name]
        require(commands.count(prev) == programs.count(prev) == 1, name)
        commands = commands.replace(prev, h)
        programs = programs.replace(prev, h)
    commands = commands.removesuffix("exit /b 0\n")
    for name, unit in [("lean-reloc", "windows-reloc"), ("VerifyAssembly", "windows-verify")]:
        h = TOOLS[name+".exe"]
        commands += (f'echo Linking {name}\n'
                     f'"%tools%\\lean-link.exe" --expect {h} win_start "%dest%\\bin\\{name}.exe" '
                     f'"%dest%\\obj\\{unit}.o" "%dest%\\obj\\mathlib4-sha256.o" || exit /b 1\n')
        programs += f"{h}  {name}.exe\n"
    return dos(commands + "exit /b 0\n"), dos(programs)


def generate(old, modules, runtime, proxy, repack, seed, out):
    require(os.name == "nt" and not os.path.lexists(out), "fresh Windows directory required")
    require(not any(out.is_relative_to(p) for p in (old, modules, runtime, proxy, repack, seed)),
            "use separate input and output directories")
    baseline = {k: h for h, k in (line.split("  ") for line in
                                 load(old/LIST, BASE).decode("ascii").splitlines())}
    data = load(modules/"ASSEMBLY.json", lean.REPACK_CATALOG)
    catalog = json.loads(data)
    require(catalog["format"] == "LeanAsm.reloc64.v1" and len(catalog["files"]) == 12134 and
            catalog["native"] == baseline[ROOT+"NATIVE.json"], "unexpected module profile")
    run_files = support(runtime, lean.REPACK_RUNTIME)
    elan_files = support(proxy, elan.REPACK_INPUTS)
    for k, stamp in TOOLS.items():
        load((repack if k == "repack.o" else seed)/k, stamp)
    require(lean.hash_path(repack/"lean-repack.exe") == lean.REPACK_PACKER, "unexpected packer")
    for app in ("lean-link", "lean-assemble"):
        k = "Seeds/"+app+".exe"
        load(old/k, baseline[k])
    out.mkdir(parents=True)
    files = {}

    def write(k, content):
        require(k not in files and lean.safe(k) == k, k)
        p = out/k
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("xb") as stream:
            stream.write(content)
        files[k] = digest(content)

    write("Seeds/lean-link.exe", load(old/"Seeds/lean-link.exe", baseline["Seeds/lean-link.exe"]))
    write("Seeds/lean-reloc.exe", load(seed/"lean-reloc.exe", TOOLS["lean-reloc.exe"]))
    tool = out/"Seeds/lean-reloc.exe"
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        w = Path(tmp)
        prefix = "Inputs/Elan-Rebuild/"
        original = {k[len(prefix):]: h for k, h in baseline.items() if k.startswith(prefix)}
        original.update(elan.TOOLS)
        lean_data = lean.generate(lean.profile(), True, True, bootstrap=True, repack=run_files)
        elan_data = elan.generate(original, bootstrap=True, repack=elan_files)
        lean.build_driver(w, lean.EXE, lean_data, native=True, from_text=True, objects=w/"lean")
        lean.build_driver(w, elan.EXE, elan_data, native=True, elan=True, objects=w/"elan")
        updated = {"windows-lean-pack": repack/"repack.o", "driver-lean": w/"lean/driver.o",
                   "driver-elan": w/"elan/driver.o", "driver-inputs": w/"lean/inputs.o"}
        new = {"windows-reloc": seed/"reloc.o", "windows-verify": seed/"verify.o"}
        rows = load(old/"OBJECTS.tsv", baseline["OBJECTS.tsv"]).decode("ascii").splitlines()
        require(len(rows) == 43 and rows[0] == HEADER, "object profile")
        table = [HEADER]

        def convert(unit, obj):
            raw = obj.read_bytes()
            source = w/(unit+".s")
            back = w/(unit+".back")
            invoke(tool, "dump", obj, source)
            invoke(tool, "build", source, back)
            text = source.read_bytes()
            require(text.startswith(b".reloc64 COFF\n") and back.read_bytes() == raw, unit)
            write("Sources/"+unit+".s", text)
            table.append("\t".join(map(str, (unit, digest(raw), digest(text), len(raw),
                                            len(text), len(text.splitlines())))))

        for row in rows[1:]:
            unit, obj_sha, src_sha, *_ = row.split("\t")
            if unit in updated:
                convert(unit, updated[unit])
            else:
                source = old/"Sources"/(unit+".s")
                load(source, src_sha)
                obj = w/(unit+".o")
                invoke(old/"Seeds/lean-assemble.exe", "--expect", obj_sha, source, obj)
                load(obj, obj_sha)
                convert(unit, obj)
        for unit, obj in new.items():
            convert(unit, obj)
        write("OBJECTS.tsv", ("\n".join(table)+"\n").encode("ascii"))
        link, program = scripts(old, baseline, {"lean-pack.exe": lean.REPACK_PACKER,
                                                lean.EXE: lean.hash_path(w/lean.EXE),
                                                elan.EXE: lean.hash_path(w/elan.EXE)})
        write("Link-Tools.cmd", link)
        write("PROGRAMS.txt", program)

    write("Build.cmd", dos((HERE/"Bootstrap-Reloc.cmd").read_text("ascii")))
    write("README.txt", (HERE/"Bootstrap-Reloc.txt").read_text("utf-8")
          .replace("\n", "\r\n").encode("utf-8-sig"))
    write(ROOT+"ASSEMBLY.json", data)
    for k, h in sorted(catalog["files"].items()):
        if k.startswith("src/"):
            require(re.fullmatch(r"src/[A-Za-z0-9_.']+\.s", k), k)
            write(ROOT+k, load(modules/k, h))
        else:
            require(k.startswith("LICENSES/") and h == baseline[ROOT+k], k)
    for prefix, folder, table in [(RUNTIME, runtime, run_files), (ELAN, proxy, elan_files)]:
        for k, h in sorted(table.items()):
            write(prefix+k, load(folder/k, h))
    for k, h in sorted(baseline.items()):
        if k not in files and not k.startswith((ROOT+"src/", RUNTIME, ELAN, "Seeds/", "Sources/")):
            write(k, load(old/k, h))
    require(sum(k.startswith(ROOT+"src/") for k in files) == 12120, "missing modules")
    require(sum(k.endswith(".s") for k in files) == 13155 and
            not any(k.lower().endswith((".o", ".obj", ".dll", ".a")) for k in files), "inputs")
    require({k for k in files if k.endswith(".exe")} ==
            {"Seeds/lean-reloc.exe", "Seeds/lean-link.exe"}, "seeds")
    write(LIST, lean.inventory_bytes(files))
    print("Repack Windows kit", len(files), files[LIST])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ["old", "modules", "runtime", "proxy", "repack", "seed"]
    for key in keys + ["out"]:
        parser.add_argument("--"+key, required=True, type=Path)
    args = parser.parse_args()
    generate(*(getattr(args, key).resolve(strict=True) for key in keys), args.out.resolve())
