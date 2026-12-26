#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Prepare a text-only Elan assembly archive from the trusted Windows project."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
import zipfile

import elan_emit as emit
import elan_imports as imp
from elan_build import COMMIT, TREE
from elan_native import TARGET, ELAN_LIBS, windows_env
from elan_package import read_index, units
from assembly_export import entry
from combined import validate_name
from rebuild_sdk import digest, hash_path, require, resource_failure, stable, wait_memory

SUMMARY = "ELAN-SOURCES.json"
PATTERN = re.compile(r"[a-f0-9]{64}")
NATIVE = ("-Wa,-mbig-obj", "-Wa,--noexecstack")
PROJECT = {"crate": 148, "entry": 1, "allocator": 1, "native": 161}


def runner(tools, reserve):
    require(os.name == "nt" and 0 <= reserve <= 1048576, "use Windows and a valid memory reserve")

    def run(cwd, exe, *args):
        require(exe.parent in tools and exe.is_file(), "missing build tool " + exe.name)
        for trial in range(3):
            wait_memory(reserve)
            try:
                reply = subprocess.run([exe, *args], cwd=cwd, env=windows_env(tools, cwd),
                                       stdin=subprocess.DEVNULL, capture_output=True, timeout=2400,
                                       creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            except OSError as exc:
                if trial == 2 or getattr(exc, "winerror", 0) not in (8, 14, 1455):
                    raise
            else:
                if not reply.returncode:
                    return reply.stdout
                if trial == 2 or not resource_failure(reply.returncode, reply.stderr):
                    raise RuntimeError(f"{exe.name} returned {reply.returncode}: {reply.stderr[:600]!r}")
            time.sleep(5)
    return run


def symbol_table(recipe):
    names, rows = recipe["members"], recipe["symbols"]
    require(isinstance(names, list) and names and all(isinstance(x, str) for x in names) and isinstance(rows, list)
            and all(type(i) is int and 0 <= i < len(names) and isinstance(s, str)
                    and s.isascii() and s and "\0" not in s for i, s in rows), "bad link index")


def catalog(meta):
    require(meta["schema"] == 1 and meta["target"] == TARGET and meta["version"] == "4.2.4"
            and meta["commit"] == COMMIT and meta["tree"] == TREE
            and PATTERN.fullmatch(meta["reference"]), "wrong Elan build")
    table = meta["project"]
    require(Counter(x["kind"] for x in table.values()) == PROJECT, "wrong project inputs")
    expected = {"support/aliases.s", "support/symbols.s"}
    native, libs = set(), set()
    for key, row in table.items():
        kind = row["kind"]
        require(PATTERN.fullmatch(row["object"]) and isinstance(row["flags"], list)
                and set(row["flags"]) <= set(NATIVE), "bad object digest or assembler flags")
        if kind == "native":
            require(key == "c-" + row["object"], "wrong native identity")
            native.add(key)
        else:
            require(not row["flags"], "unexpected Rust flags")
            if kind == "crate":
                lib = "lib" + key + ".rlib"
                require(emit.RLIB.fullmatch(lib), "bad crate name")
                libs.add(lib)
            else:
                require(key == {"allocator": "rust_allocator", "entry": "elan_init"}[kind], "bad entry name")
        expected.add("src/" + key + ".s")
    require(libs == meta["crates"].keys() == set(meta["order"]) and len(meta["order"]) == len(libs)
            and ELAN_LIBS <= {emit.RLIB.fullmatch(k)[1] for k in libs}, "wrong crate set")
    used = []
    for lib, recipe in meta["crates"].items():
        symbol_table(recipe)
        key = lib[3:-5]
        require(recipe["members"].count(key) == 1 and set(recipe["members"]) <= {key} | native,
                "bad crate contents")
        used.extend(k for k in recipe["members"] if k != key)
    require(len(used) == 163 and set(used) == native, "wrong native dependencies")
    std = meta["std"]
    require(len(std["order"]) == len(set(std["order"])) == 20
            and set(std["order"]) == std["libraries"].keys() and not libs.intersection(std["order"])
            and all(emit.RLIB.fullmatch(k) and PATTERN.fullmatch(h) for k, h in std["libraries"].items())
            and std["order"][0].startswith("libstd-") and std["order"][-1].startswith(emit.BUILTIN)
            and len(std["units"]) == 18 and std["aliases"] == 36, "wrong Rust runtime")
    for i, row in enumerate(std["units"]):
        require(row["lib"] in std["libraries"] and row["source"] == f"std/u{i:02}.s"
                and PATTERN.fullmatch(row["object"]) and PATTERN.fullmatch(row["bitcode"]),
                "wrong standard unit")
        expected.add(row["source"])
    imports = meta["imports"]
    symbol_table(imports)
    require(len(imports["members"]) == 275 and len(imports["symbols"]) == 526
            and set(imports["members"]) == imports["labels"].keys() == imports["objects"].keys()
            and len(imports["labels"]) == 275, "wrong import recipe")
    for name in imports["members"]:
        require(imp.NAMES.fullmatch(name) and not name.startswith(imp.PRNG)
                and PATTERN.fullmatch(imports["objects"][name]), "bad import member")
        expected.add("imports/" + name[:-2] + ".s")
    for name, _ in emit.prng_recipe()[0]:
        expected.add("imports/" + name[:-2] + ".s")
    require(len(expected) == 609, "unexpected number of assembly inputs")
    return expected


def inspect(z):
    names = z.namelist()
    require(len(names) == len({k.casefold() for k in names}) and SUMMARY in names, "duplicate or missing entry")
    require(all(info.file_size <= 128 << 20 for info in z.infolist()) and
            sum(info.file_size for info in z.infolist()) <= 512 << 20, "oversized source archive")
    for key in names:
        validate_name(key)
    meta = json.loads(z.read(SUMMARY))
    sources = catalog(meta)
    notices = json.loads(z.read("LICENSES/NOTICES.json"))
    require(notices["commit"] == COMMIT and notices["tree"] == TREE and len(notices["crates"]) == 268,
            "wrong notices")
    licenses = {"LICENSES/" + n: h for n, h in notices["files"].items()}
    require(set(names) - {SUMMARY} == meta["files"].keys() ==
            (sources | licenses.keys() | {"LICENSES/NOTICES.json"}), "unexpected archive contents")
    require(licenses.items() <= meta["files"].items(), "inconsistent license hashes")
    for k, h in meta["files"].items():
        data = z.read(k)
        require(b"\0" not in data and digest(data) == h, "changed or binary entry: " + k)
    for members in (meta["imports"]["labels"].items(), emit.prng_recipe()[0]):
        for name, label in members:
            require(z.read("imports/" + name[:-2] + ".s") == imp.emit(name, label), "changed import source")
    return meta


def pack(args):
    root, rust, llvm, notices = (k.resolve(strict=True) for k in (args.build, args.rust, args.llvm, args.notices))
    dest = args.out.resolve()
    require(not dest.exists() and not any(dest.is_relative_to(p) for p in (root, rust, llvm.parent, notices)),
            "choose a new separate ZIP")
    call = runner([llvm], args.reserve_mib)
    build = root / "native"
    result = json.loads((build / "BUILD.json").read_bytes())
    require(hash_path(build / "elan-init.exe") == result["exe_sha256"], "modified reference")
    files, _ = units(build, result)
    licenses = read_index(notices, "NOTICES.json")
    order, lib, symbols, used = emit.link_inputs(root, result)
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        scratch = Path(td)
        path = scratch / "text.zip"
        manifest = {}
        with zipfile.ZipFile(path, "x") as z:
            def add(key, data):
                validate_name(key)
                require(key not in manifest and b"\0" not in data, "duplicate or binary input: " + key)
                entry(z, key, data)
                manifest[key] = digest(data)

            project, recipes = {}, {}
            for key, info in sorted(result["units"].items()):
                source = files["assembly/" + key + "/module.s"].read_bytes()
                require(digest(source) == info["assembly"], "changed source " + key)
                add("src/" + key + ".s", source)
                project[key] = dict(kind=info["kind"], object=info["normalized"], flags=info.get("flags", []))
                if info["kind"] == "crate":
                    name = "lib" + key + ".rlib"
                    raw = files["libraries/" + name].read_bytes()
                    require(digest(raw) == info["archive"], "changed library")
                    recipes[name] = emit.crate_recipe(raw, key, info)
            add("support/symbols.s", emit.anchors(symbols.read_bytes()))
            imports = emit.import_recipe(lib.read_bytes(), used[imp.IMPORT], add)
            for name, label in emit.prng_recipe()[0]:
                add("imports/" + name[:-2] + ".s", imp.emit(name, label))
            std = emit.standard(rust, result["std_inputs"], used, llvm, scratch, call, add)
            for name in sorted([*licenses["files"], "NOTICES.json"]):
                add("LICENSES/" + name, (notices / name).read_bytes())
            meta = dict(schema=1, commit=COMMIT, tree=TREE, version="4.2.4", target=TARGET,
                        reference=result["exe_sha256"], project=project, crates=recipes, order=order,
                        imports=imports, std=std, files=manifest)
            entry(z, SUMMARY, stable(meta))
        with zipfile.ZipFile(path) as z:
            require(inspect(z) == meta, "metadata roundtrip")
        path.rename(dest)
    print("Verified", len(catalog(meta)), "assembly sources", dest.name, hash_path(dest), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("build", "rust", "notices", "llvm", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--reserve-mib", type=int, default=4096)
    pack(parser.parse_args())
