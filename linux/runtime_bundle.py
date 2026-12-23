#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Publish, audit or reassemble the 170 Linux x86-64 runtime units."""
import argparse
from collections import Counter
import io
import json
from pathlib import Path
import re
import tempfile
import zipfile

from runtime_export import (COMMON, HERE, LEAN, LIBS, LOCAL_FLAGS, PLATFORM, PLATFORM_C, SOLVER,
                            TARGET, canonical, cpp, digest, hash_path, normalize, require, run)
from runtime_inputs import INPUT_LOCK, packages, verify as verify_inputs
from runtime_link import EVERYTHING_C, RUNTIME_INPUTS, check_runtime
from assembly_export import entry
from cadical_source import CADICAL, CADICAL_SHA256, source_files, library_units
from native_archive import audit_archive

# With logging disabled this object has no global definitions. It is still an
# archive member. Its exact ELF bytes are compared on both sides of packing.
EMPTY_LOG = "f814245062da26843698faf8702ceabfde960e8594e019e4949bc7c60c41f587"
HEADERS = ("config.h", "lean.h", "lean_libuv.h", "version.h")
NOTICES = ("LICENSES/CaDiCaL/LICENSE", "LICENSES/Lean/LICENSE", "LICENSES/Lean/LICENSES")
FILES = ("code.s", "code.o", "code.disasm.txt")
DRIVERS = {**{"lean/" + k: v for k, v in cpp.SHELL.items()}, PLATFORM: "platform.o"}
EXAMPLE = ("Everything.lean", "Everything.c", "Everything.s", "Everything.o", "Everything.disasm.txt")


def source_map(cad):
    result = {}
    for key, (kind, _) in cpp.sources().items():
        if kind == "include":
            continue
        file = "generated/ffi.cpp" if key == "util/ffi.cpp" else "src/" + key
        result["lean/" + key] = kind, "sources/" + file
    for key in library_units(cad):
        result["cadical/" + key[4:]] = "solver", "cadical/" + key
    result[PLATFORM] = "platform", PLATFORM
    require(Counter(k for k, _ in result.values()) ==
            dict(core=41, rt=34, shell=2, solver=92, platform=1), "unexpected runtime composition")
    return result


def table(units):
    text = ["unit\tkind\tsource\tassembly\tobject\tdisassembly\n"]
    for name, row in sorted(units.items()):
        base = "units/" + name + "/"
        text.append("\t".join((row["id"], row["input"]["kind"], name,
                               *(base + n for n in FILES))) + "\n")
    return "".join(text).encode()


def verify_library(name, data, spec):
    require(digest(data) == spec["files"][LIBS[name]], "wrong static library " + name)
    rows = spec["units"]
    objects = {row["id"] + ".o": row["direct"] for row in rows.values() if row["input"]["kind"] == name}
    empty = set()
    if name == "solver":
        key = rows["cadical/logging.cpp"]["id"] + ".o"
        require(objects[key] == EMPTY_LOG, "unexpected logging object")
        empty.add(key)
    audit_archive(io.BytesIO(data), objects, unindexed=empty)


def check_zip(file):
    with zipfile.ZipFile(file) as z:
        keep = set()

        def read(key):
            keep.add(key)
            return z.read(key)

        spec = json.loads(read("RUNTIME.json"))
        rows, cfg = spec["units"], spec["config"]
        require(cfg["schema"] == 1 and cfg["revision"] == cpp.REVISION and cfg["target"] == TARGET
                and cfg["assembler"] == cpp.AS_FLAGS and cfg["common"] == COMMON
                and cfg["lean"] == LEAN and cfg["solver"] == SOLVER, "wrong runtime build")
        inputs = read("INPUTS.json")
        meta = json.loads(inputs)
        require(cfg["input_manifest"] == digest(inputs) == INPUT_LOCK and meta["packages"] == packages() and
                meta["cadical"] == CADICAL_SHA256, "unexpected input lock")
        cad = source_files(read(CADICAL))
        sources = source_map(cad)
        require(set(sources) == set(rows) and set(spec["files"]) == RUNTIME_INPUTS, "wrong runtime set")
        require(read("UNITS.tsv") == table(rows), "inconsistent paths")
        require(read("dso-handle.s").replace(b"\r\n", b"\n") ==
                (HERE / "dso-handle.s").read_bytes().replace(b"\r\n", b"\n"), "wrong ABI helper")
        require(read("LICENSE") == (HERE.parent / "LICENSE").read_bytes(), "missing project license")
        expected = {"src/" + k for k in cpp.sources()}
        require(set(cfg["headers"]) == set(HEADERS), "different SDK header set")
        expected.update({*NOTICES,
                         "generated/target.h", "generated/ffi.cpp", "generated/icu.h",
                         "generated/githash.h", "cadical/cadical.hpp"})
        expected.update("sdk/lean/" + p for p in cfg["headers"])
        hashes = {k: digest(read("sources/" + k)) for k in sorted(expected)}
        require(digest(canonical(hashes)) == cfg["sources"] and
                all(hashes["src/" + k] == h for k, (_, h) in cpp.sources().items()) and
                hashes["cadical/cadical.hpp"] == cpp.CADICAL and
                hashes["LICENSES/CaDiCaL/LICENSE"] == digest(cad["LICENSE"]) and
                all(hashes["sdk/lean/" + k] == v for k, v in cfg["headers"].items()),
                "changed runtime sources or SDK headers")
        require(digest(read(PLATFORM)) == PLATFORM_C, "wrong platform input")
        for i, (key, (kind, src)) in enumerate(sources.items()):
            data = cad[src[8:]] if kind == "solver" else read(src)
            unit = rows[key]
            item = dict(name=key, kind=kind, source=digest(data))
            if key in LOCAL_FLAGS:
                item["local_flags"] = LOCAL_FLAGS[key]
            require(unit["input"] == item and unit["id"] == f"u{i:03}", "wrong input for " + key)
            parts = {n: read("units/" + key + "/" + n) for n in FILES}
            require(unit["files"] == {n: digest(v) for n, v in parts.items()} and
                    unit["direct"] == digest(normalize(parts["code.o"], "linux")) and
                    b".intel_syntax noprefix" in parts["code.s"] and
                    b"file format elf64-x86-64" in parts["code.disasm.txt"], "wrong output for " + key)
        for kind, name in LIBS.items():
            verify_library(kind, read(name), spec)
        for key, name in DRIVERS.items():
            require(digest(read(name)) == spec["files"][name] == rows[key]["direct"], "wrong " + name)
        example = json.loads(read("example/LINK.json"))
        require(example["runtime"] == spec["files"] and example["target"] == TARGET and
                example["runtime_sha256"] == digest(read("RUNTIME.json")) and
                example["files"]["Everything.c"] == EVERYTHING_C and example["required"] == 11542 and
                example["direct_sha256"] == example["files"]["Everything.o"], "unexpected example link")
        for name in EXAMPLE:
            require(digest(read("example/" + name)) == example["files"][name], "changed " + name)
        require(len(z.namelist()) == len(keep) and set(z.namelist()) == keep, "wrong archive entries")
        print("Verified", len(rows), "ELF units,", len(keep), "files,", hash_path(file), flush=True)
    return spec, example


def create(args):
    root, src, sdk, files, example = (v.resolve(strict=True) for v in
                                    (args.runtime, args.inputs, args.sdk, args.source, args.example))
    out = args.out.resolve()
    require(not out.exists() and not any(out.is_relative_to(p) for p in (root, src, example)),
            "choose a new separate output ZIP")
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(sdk) as z:
        meta = json.loads(z.read("BUILD.json"))
        require(meta["kind"] == "sdk" and meta["platform"] == "linux", "wrong SDK")
        platform = z.read(PLATFORM)
    spec = check_runtime(root, verify_inputs(src), meta["configuration"])
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        temp = Path(td) / "Runtime.zip"
        with zipfile.ZipFile(temp, "x") as z:
            entry(z, "RUNTIME.json", (root / "RUNTIME.json").read_bytes())
            entry(z, "INPUTS.json", (src / "INPUTS.json").read_bytes())
            entry(z, "UNITS.tsv", table(spec["units"]))
            entry(z, "dso-handle.s", (HERE / "dso-handle.s").read_bytes().replace(b"\r\n", b"\n"))
            entry(z, "LICENSE", (HERE.parent / "LICENSE").read_bytes())
            entry(z, CADICAL, files.read_bytes())
            entry(z, PLATFORM, platform)
            for path in sorted((root / "sources").rglob("*")):
                if path.is_file():
                    require(path.resolve().is_relative_to(root), "external source")
                    entry(z, path.relative_to(root).as_posix(), path.read_bytes())
            for name in sorted(spec["files"]):
                entry(z, name, (root / name).read_bytes())
            for key, row in sorted(spec["units"].items()):
                for name in FILES:
                    part = root / "units" / row["id"] / name
                    entry(z, "units/" + key + "/" + name, part.read_bytes())
            for name in (*EXAMPLE, "LINK.json"):
                entry(z, "example/" + name, (example / name).read_bytes())
        check_zip(temp)
        temp.rename(out)


def source_files_for(spec):
    """Only fixed paths, validated source names, metadata and notices are allowed."""
    cfg, rows = spec["config"], spec["units"]
    require(cfg["schema"] == 1 and cfg["target"] == TARGET and cfg["revision"] == cpp.REVISION
            and cfg["input_manifest"] == INPUT_LOCK and cfg["assembler"] == cpp.AS_FLAGS
            and cfg["common"] == COMMON and cfg["lean"] == LEAN and cfg["solver"] == SOLVER
            and set(cfg["headers"]) == set(HEADERS) and set(spec["files"]) == RUNTIME_INPUTS,
            "wrong assembly build")
    cad = ["src/"+k[8:] for k in rows if re.fullmatch(r"cadical/[\w-]+\.(?:cpp|c)", k)]
    expected = source_map(cad)
    require(set(rows) == set(expected), "wrong assembly units")
    result = {"RUNTIME.json", "example/LINK.json", "example/Everything.s", "dso-handle.s",
              "LICENSE", *("sources/"+n for n in NOTICES)}
    for i, (key, (kind, _)) in enumerate(expected.items()):
        row = rows[key]
        require(row["id"] == f"u{i:03}" and row["input"]["name"] == key and
                row["input"]["kind"] == kind and row["direct"] == row["files"]["code.o"]
                and re.fullmatch("[0-9a-f]{64}", row["direct"]), "invalid unit " + key)
        if key in DRIVERS:
            require(row["direct"] == spec["files"][DRIVERS[key]], "different driver")
        result.add("units/" + key + "/code.s")
    return result


def check_sources(file):
    with zipfile.ZipFile(file) as z:
        raw = z.read("RUNTIME.json")
        spec, manifest = json.loads(raw), json.loads(z.read("ASSEMBLY.json"))
        names = source_files_for(spec)
        require(manifest["schema"] == 1 and set(manifest["files"]) == names and
                set(z.namelist()) == names | {"ASSEMBLY.json"} and len(z.namelist()) == len(names)+1,
                "extra, missing or duplicate archive entry")
        for k, h in manifest["files"].items():
            require(digest(z.read(k)) == h, "changed archive entry: " + k)
        for key, row in spec["units"].items():
            require(manifest["files"]["units/"+key+"/code.s"] == row["files"]["code.s"],
                    "assembly mismatch: " + key)
        ref = json.loads(z.read("example/LINK.json"))
        require(ref["target"] == TARGET and ref["runtime"] == spec["files"] and
                ref["runtime_sha256"] == digest(raw) and ref["required"] == 11542 and
                ref["direct_sha256"] == ref["files"]["Everything.o"] and
                ref["files"]["Everything.s"] == manifest["files"]["example/Everything.s"] and
                ref["files"]["Everything.c"] == EVERYTHING_C, "wrong example")
        require(z.read("dso-handle.s") == (HERE/"dso-handle.s").read_bytes().replace(b"\r\n", b"\n")
                and z.read("LICENSE") == (HERE.parent/"LICENSE").read_bytes(), "wrong ABI or license")
    print("Verified", len(spec["units"])+2, "assembly inputs,", hash_path(file), flush=True)
    return spec, ref


def pack_sources(file, out):
    spec, _ = check_zip(file)
    require(not out.exists(), "choose a new separate assembly archive")
    out.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        path = Path(td)/"runtime.zip"
        files = {}
        with zipfile.ZipFile(file) as z, zipfile.ZipFile(path, "x") as dst:
            for name in sorted(source_files_for(spec)):
                data = z.read(name)
                files[name] = digest(data)
                entry(dst, name, data)
            entry(dst, "ASSEMBLY.json", canonical(dict(schema=1, files=files)))
        check_sources(path)
        path.rename(out)


def inspect_bundle(file):
    with zipfile.ZipFile(file) as z:
        sources = "ASSEMBLY.json" in z.namelist()
    return (*(check_sources(file) if sources else check_zip(file)), sources)


def restore(file, tools, out, reserve):
    """Use the archived .s files as the sole source of the rebuilt machine code."""
    spec, example, sources = inspect_bundle(file)
    require(not out.exists() and not out.is_relative_to(tools.parent) and
            not file.is_relative_to(out), "choose a fresh output path")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as td, zipfile.ZipFile(file) as z:
        tmp = Path(td)
        dst = tmp / "result"
        dst.mkdir()

        def assemble(key, name, expected):
            (tmp / "input.s").write_bytes(z.read(key))
            run(tools, tmp, "clang", ["-cc1as", "-triple", TARGET, *cpp.AS_FLAGS,
                                      "input.s", "-o", name], reserve)
            require(hash_path(tmp / name) == expected, "different ELF for " + key)

        groups = {kind: [] for kind in LIBS}
        for i, (key, row) in enumerate(sorted(spec["units"].items()), 1):
            name = row["id"] + ".o"
            assemble("units/" + key + "/code.s", name, row["direct"])
            if key in DRIVERS:
                (tmp / name).rename(dst / DRIVERS[key])
            else:
                groups[row["input"]["kind"]].append(name)
            if i % 20 == 0:
                print("Reassembled", i, flush=True)
        for kind, name in LIBS.items():
            run(tools, tmp, "llvm-ar", ["rcsD", name, *groups[kind]], reserve)
            verify_library(kind, (tmp / name).read_bytes(), spec)
            (tmp / name).rename(dst / name)
        assemble("example/Everything.s", "Everything.o", example["direct_sha256"])
        assemble("dso-handle.s", "dso-handle.o", example["dso_handle_sha256"])
        for name in ("Everything.o", "dso-handle.o"):
            (tmp / name).rename(dst / name)
        # The packaging step also uses these data files. Only fixed paths are
        # copied. Every executable input above is reconstructed from assembly.
        headers = () if sources else tuple("sdk/lean/" + name for name in HEADERS)
        for key in (*NOTICES, *headers):
            path = dst / "sources" / key
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(z.read("sources/" + key))
        (dst / "RUNTIME.json").write_bytes(z.read("RUNTIME.json"))
        dst.rename(out)
        print("Identical ELF objects, 3 static libraries, 3 drivers, example and ABI helper", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    for arg in ("runtime", "verify", "restore", "pack-sources"):
        mode.add_argument("--" + arg, type=Path)
    for arg in ("out", "inputs", "sdk", "source", "example", "clang-dir"):
        p.add_argument("--" + arg, type=Path)
    p.add_argument("--reserve-mib", type=int, default=4096)
    p.add_argument("--sha256", help="expected SHA-256 for the input ZIP")
    a = p.parse_args()
    if a.sha256:
        src = a.verify or a.restore or a.pack_sources
        require(src and hash_path(src) == a.sha256, "wrong input archive digest")
    if a.verify:
        inspect_bundle(a.verify.resolve(strict=True))
    elif a.pack_sources:
        if not a.out:
            p.error("use --pack-sources Runtime.zip --out Runtime-Assembly.zip")
        pack_sources(a.pack_sources.resolve(strict=True), a.out.resolve())
    elif a.restore:
        if not a.clang_dir or not a.out or not 0 <= a.reserve_mib <= 1048576:
            p.error("use --clang-dir, --out and a valid --reserve-mib")
        restore(a.restore.resolve(strict=True), a.clang_dir.resolve(strict=True), a.out.resolve(), a.reserve_mib)
    elif all((a.out, a.inputs, a.sdk, a.source, a.example)):
        create(a)
    else:
        p.error("use --runtime --inputs --sdk --source --example --out")
