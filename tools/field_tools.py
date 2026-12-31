#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Prepare the fixed field assembler, archive and linker sample for both x86-64 hosts."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from field_export import PROGRAMS
from field_inputs import previous
from repack_package import PROFILE, SEEDS, check, digest, file_hash, verified
from table_corpus import save

TOOLS = {
    "Windows": {
        "fields.o": "18d6299da40885be79549cf124385436df177980770a1013fb00233c65e3846f",
        "fieldlib.o": "8b5624838ec8c685490b6c19e62c5b62d9d3d6fd49fcd8bedd1d09be709eb88a",
        "fieldpack.o": "74991de0d9b7894a3893c29882a1f5fa2edf115e894366f6669edf31889e9bc2",
        "lean-fieldlib.exe": "ebb3749f23954776531916a0ef2195c790fbc10a1841a2c60c8fd0380f5526cd",
        "lean-fieldpack.exe": "5aa1bc8c2f1b68baf3709dc16d2552f3b22c2331750a4089a316496b738d92d8"
    },
    "Linux": {
        "fields.o": "bd8ee47f3877cb2f0023b9f14a893e60e1bf49b5526242c9c7adbfdfe1953d81",
        "fieldlib.o": "41d21c0359b6b8139d0948ebf7c0956b0387a05af59223224bda9cc02d773423",
        "fieldpack.o": "7c737f4be82dd248e525900ddcaaddc65e5f30b1ab2fd84c2ea6feec12d45a19",
        "lean-fieldlib": "9e7f97e0ee8ed468d1ea07cca883e48ec05cad5cc8d6b4e1accfd390d7f5c9fd",
        "lean-fieldpack": "1a58408ae80b72f5fd45bc01926c6031b62ee4d1d239ca03ce138a34d1de7d41"
    }
}
RENAME = {"reloc": "fields", "reloc-z": "fieldlib", "repack": "fieldpack"}


def run(*command):
    subprocess.run(command, stdin=subprocess.DEVNULL, check=True, timeout=180,
                   stdout=subprocess.DEVNULL)


def prepare(old, exports, drivers, output):
    files = previous(old, "Linux")
    output.mkdir()
    host = "Windows" if os.name == "nt" else "Linux"
    reader = exports[host]/("lean-fields.exe" if os.name == "nt" else "lean-fields")
    check(file_hash(reader) == PROGRAMS[host], "field assembler")
    prior = old/host/SEEDS[host][0]
    check(file_hash(prior) == files[prior.relative_to(old).as_posix()], "conversion tool")
    plan = {}
    for target, pins in TOOLS.items():
        suffix = ".exe" if target == "Windows" else ""
        assembler, linker = "lean-fields"+suffix, SEEDS[target][1]
        obj, programs = {}, {}
        save(output/target/assembler, verified(exports[target]/assembler, PROGRAMS[target]))
        save(output/target/linker, verified(old/target/linker, files[target+"/"+linker]))
        old_plan = PROFILE["Tools"][target]
        for key, row in sorted(old_plan["objects"].items()):
            name = RENAME.get(key, key)
            with TemporaryDirectory(dir=output) as td:
                raw = Path(td)/(name+".o")
                copy = Path(td)/"copy.o"
                path = output/target/(name+".s")
                if key in RENAME:
                    src = exports[target] if name == "fields" else drivers[target]
                    save(raw, verified(src/raw.name, pins[raw.name]))
                else:
                    source = old/"Sources"/target/(key+".s")
                    check(file_hash(source) == row["source"], source)
                    run(prior, "build", source, raw)
                    check(file_hash(raw) == row["object"], raw)
                run(reader, "dump", raw, path)
                run(reader, "build", path, copy)
                check(copy.read_bytes() == raw.read_bytes(), name)
                text = path.read_bytes()
                check(text.startswith(b".field64 ") and b"\t.hex " not in text, path)
                obj[name] = dict(object=file_hash(raw), source=digest(text))
        for k, row in sorted(old_plan["programs"].items()):
            units = [RENAME.get(u, u) for u in row["units"]]
            if k.startswith("lean-reloc") or k.startswith("lean-repack"):
                app = "lean-"+units[0]+suffix
                if app == assembler:
                    units = ["fields", "inflate", "sha256"]
                    pin = PROGRAMS[target]
                else:
                    pin = pins[app]
                    check(file_hash(drivers[target]/app) == pin, app)
            else:
                app, pin = k, row["sha256"]
            check(app not in programs and set(units) <= set(obj), app)
            programs[app] = dict(sha256=pin, units=units)
        check(len(obj) == len(old_plan["objects"]) and len(programs) ==
              len(old_plan["programs"]), target)
        plan[target] = dict(objects=obj, programs=programs, seeds=[assembler, linker])
    save(output/"tools.json", (json.dumps(plan, sort_keys=True, indent=2)+"\n").encode())
    print("PASS 17 field listings", file_hash(output/"tools.json"))


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    for name in ("old", "seed-windows", "seed-linux", "windows", "linux", "output"):
        ap.add_argument("--"+name, type=Path, required=True)
    a = ap.parse_args()
    prepare(a.old.resolve(strict=True), {"Windows": a.seed_windows, "Linux": a.seed_linux},
            {"Windows": a.windows, "Linux": a.linux}, a.output.resolve())
