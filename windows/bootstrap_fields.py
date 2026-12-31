#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a Windows two-seed distribution from the field exports and verified link plans."""
from argparse import ArgumentParser
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from bootstrap import dos
from bootstrap_repack import (ELAN, HERE, LIST, RUNTIME, digest, elan, invoke,
                              lean, load, require)
from tool_images import HEADER

BASE = "d90c62a1531e6ec8441c639967d7214de78fe72a90d857485a0716e222c43f27"
INPUTS = "b64bf63048601ad13ec47341be2e565e3b55195d1d28c63e59cd5fcde53e5572"
PROGRAMS = {
    "lean-fields.exe": "e7d965226973c2114a87bf8256f04849fc304da4df0f36156915520573afb63c",
    "lean-fieldlib.exe": "ebb3749f23954776531916a0ef2195c790fbc10a1841a2c60c8fd0380f5526cd",
    "lean-pack.exe": lean.FIELD_PACKER,
    "LeanRebuild.exe": "7d0c9e4c868d821c8388b88e8248c500dcb9ccfbad2103fdb1407f5d2f9148e2",
    "ElanRebuild.exe": "e857924a10bb52c047cc3030812a82f255a4591882df0adc4d11e9a8bb897430",
}
OBJECTS = {
    "fields.o": "18d6299da40885be79549cf124385436df177980770a1013fb00233c65e3846f",
    "fieldlib.o": "8b5624838ec8c685490b6c19e62c5b62d9d3d6fd49fcd8bedd1d09be709eb88a",
    "fieldpack.o": "74991de0d9b7894a3893c29882a1f5fa2edf115e894366f6669edf31889e9bc2",
    "inflate.o": "8c13a4700fb057a768f27982ce17e67bf11146fcd0243e1844b483b39b9e8ee5",
}
PREFIXES = {"Modules/": "Inputs/Lean-Rebuild/Modules/", "Runtime/": RUNTIME,
            "Elan/": ELAN, "Link-Sources/": "Inputs/Lean-Rebuild/Link-Sources/"}


def manifest(root, pin):
    data = load(root/LIST, pin)
    entries = [s.split("  ", 1) for s in data.decode("ascii").splitlines()]
    result = {lean.safe(k): h for h, k in entries}
    require(len(result) == len(entries), "duplicate names")
    return result


def commands(original):
    names = {"lean-reloc.exe": "lean-fields.exe", "lean-library.exe": "lean-fieldlib.exe"}
    cmds = original("Link-Tools.cmd").decode("ascii").replace("\r\n", "\n")
    programs = original("PROGRAMS.txt").decode("ascii").replace("\r\n", "\n")
    rows = []
    for line in programs.splitlines():
        old_pin, stem = line.split("  ")
        name = names.get(stem, stem)
        pin = PROGRAMS.get(name, old_pin)
        require(cmds.count(old_pin) == 1, stem)
        cmds = cmds.replace(old_pin, pin)
        if name != stem:
            before, after = stem[:-4], name[:-4]
            unit = "windows-"+before[5:]+".o"
            require(cmds.count(unit) == 1, unit)
            cmds = cmds.replace(before, after).replace(
                unit, "windows-"+after[5:]+'.o" "%dest%\\obj\\windows-inflate.o')
        rows.append(pin+"  "+name+"\n")
    require(len(rows) == 10 and cmds.count("windows-inflate.o") == 2, "tool links")
    return dos(cmds), dos("".join(rows))


def generate(old, inputs, seed, packer, library, output):
    require(os.name == "nt" and not os.path.lexists(output), "fresh Windows output required")
    require(not any(output.is_relative_to(p) for p in (old, inputs, seed, packer, library)),
            "separate output")
    base = manifest(old, BASE)
    prepared = manifest(inputs, INPUTS)
    require(len(base) == 14104 and len(prepared) == 13975, "inventories")
    require(prepared["link-fields.json"] == lean.FIELD_LIBRARIES, "dependency order")
    sources, binaries, sizes = lean.text_inputs(lean.profile(), fields=True)
    expected = "".join(f"{n:08x} {h} {k}\n" for (k, h), n in zip(binaries.items(), sizes, strict=True))
    require(expected.encode() == load(inputs/"Libraries.txt", prepared["Libraries.txt"]), "links")
    require(all(prepared[k] == h for k, h in sources.items()), "dependency sources")
    files = {}
    output.mkdir()

    def relative(prefix):
        return {k[len(prefix):]: h for k, h in prepared.items() if k.startswith(prefix)}

    def write(k, body):
        require(k not in files and lean.safe(k) == k, k)
        dest = output/k
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as f:
            f.write(body)
        files[k] = digest(body)

    def original(k):
        return load(old/k, base[k])

    for path in (packer/"fieldpack.o", library/"fieldlib.o", seed/"fields.o", seed/"inflate.o"):
        load(path, OBJECTS[path.name])
    load(packer/"lean-fieldpack.exe", lean.FIELD_PACKER)
    load(library/"lean-fieldlib.exe", PROGRAMS["lean-fieldlib.exe"])
    write("Seeds/lean-link.exe", original("Seeds/lean-link.exe"))
    write("Seeds/lean-fields.exe", load(seed/"lean-fields.exe", PROGRAMS["lean-fields.exe"]))
    tool = output/"Seeds/lean-fields.exe"
    link, programs = commands(original)
    write("Link-Tools.cmd", link)
    write("PROGRAMS.txt", programs)
    with TemporaryDirectory(dir=output.parent) as td:
        w = Path(td)
        tables = lean.generate(lean.profile(), True, True, bootstrap=True, fields=True,
                               repack=relative("Runtime/"))
        lean.build_driver(w, lean.EXE, tables, native=True, from_text=True, fields=True,
                          objects=w/"lean")
        lean.build_driver(w, elan.EXE, elan.field_driver(relative("Elan/")),
                          native=True, elan=True, objects=w/"elan")
        for key in (lean.EXE, elan.EXE):
            require(lean.hash_path(w/key) == PROGRAMS[key], key)
        changed = {"windows-lean-pack": packer/"fieldpack.o", "driver-lean": w/"lean/driver.o",
                   "driver-elan": w/"elan/driver.o", "driver-inputs": w/"lean/inputs.o"}
        rows = original("OBJECTS.tsv").decode("ascii").splitlines()
        require(len(rows) == 46 and rows[0] == HEADER, "previous objects")
        table = [HEADER]

        def convert(unit, raw):
            body = raw.read_bytes()
            listing, result = w/(unit+".s"), w/(unit+".back")
            invoke(tool, "dump", raw, listing)
            invoke(tool, "build", listing, result)
            text = listing.read_bytes()
            require(body == result.read_bytes() and text.startswith(b".field64 COFF\n")
                    and b"\t.hex " not in text, unit)
            write("Sources/"+unit+".s", text)
            table.append("\t".join(map(str, (unit, digest(body), digest(text), len(body),
                                            len(text), len(text.splitlines())))))

        load(old/"Seeds/lean-reloc.exe", base["Seeds/lean-reloc.exe"])
        for line in rows[1:]:
            unit, h, oldpin, *_ = line.split("\t")
            if unit in ("windows-reloc", "windows-library"):
                continue
            if unit in changed:
                convert(unit, changed.pop(unit))
                continue
            oldsrc = old/"Sources"/(unit+".s")
            load(oldsrc, oldpin)
            obj = w/(unit+".o")
            invoke(old/"Seeds/lean-reloc.exe", "build", oldsrc, obj)
            load(obj, h)
            convert(unit, obj)
        for k, obj in (("fields", seed), ("inflate", seed), ("fieldlib", library)):
            convert("windows-"+k, obj/(k+".o"))
        require(not changed and len(table) == 47, "tool inputs")
        write("OBJECTS.tsv", ("\n".join(table)+"\n").encode("ascii"))

    write("Build.cmd", dos((HERE/"Bootstrap-Fields.cmd").read_text("ascii")))
    write("README.txt", (HERE/"Bootstrap-Fields.txt").read_text("utf-8")
          .replace("\n", "\r\n").encode("utf-8-sig"))
    for k, h in sorted(prepared.items()):
        rel = k
        for prefix, target in PREFIXES.items():
            if k.startswith(prefix):
                rel = target+k[len(prefix):]
                break
        else:
            require(k in ("MEMBERS.tsv", "link-fields.json", "Libraries.txt"), k)
        write(rel, load(inputs/k, h))
    ignored = {"link-reloc.json", "Seeds/lean-reloc.exe", "Sources/windows-reloc.s",
               "Sources/windows-library.s"}
    for k in sorted(set(base)-set(files)-ignored):
        require(not k.endswith((".exe", ".s")) and
                not k.startswith(tuple(PREFIXES.values())), k)
        write(k, original(k))
    require(len(files) == 14105 and sum(k.endswith(".s") for k in files) == 13157, "coverage")
    require({k for k in files if k.endswith(".exe")} ==
            {"Seeds/lean-link.exe", "Seeds/lean-fields.exe"}, "seeds")
    write(LIST, lean.inventory_bytes(files))
    print("PASS Windows field kit", len(files), files[LIST])


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    for key in ("old", "inputs", "seed", "packer", "library", "output"):
        ap.add_argument("--"+key, type=Path, required=True)
    a = ap.parse_args()
    generate(a.old.resolve(strict=True), a.inputs.resolve(strict=True), a.seed.resolve(strict=True),
             a.packer.resolve(strict=True), a.library.resolve(strict=True), a.output.resolve())
