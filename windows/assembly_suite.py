#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Recover the Windows Lean programs without an installed Lean, C frontend or object bundle."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import re
import tempfile
import zipfile

import cpp_archive as cpp
import solver_archive as sat
from assembly_export import AS_FLAGS, canonical, digest, entry, normalize, require
from assembly_only import ordered, run
from link_assembly import LIBS, make_exports, map_modules
from native_archive import PROGRAMS, audit_archive, hash_path, write_member
from verify_native import verify

# The paths in this table are the directories produced by link_assembly.py.
GROUPS = {"shell": "lean", "lake": "LakeMain", "checker": "LeanChecker", "export": "LeanExport",
          "ir": "LeanIR", "leanc": "Leanc", "everything": "Everything", "solver": "Solver",
          "replayc": "ReplayModules"}
EXTRAS = {"Everything": "everything", "Solver": "solver", "ReplayModules": "replayc",
          "replay_budget": "replayc", "utf8": "shell"}
LIBRARIES = {**cpp.LIBRARIES, "solver": sat.NAME}
DATA = ("RUNTIME.json", "SOLVER.json", "SUITE.json", "LICENSE", "LICENSES/Lean/LICENSE",
        "LICENSES/Lean/LICENSES", "LICENSES/CaDiCaL/LICENSE", "LICENSES/Mathlib/LICENSE")


def plan(rt, solver, suite):
    """Derive every input name and output location from fixed sets and the source inventory."""
    require(suite["schema"] == 1 and set(suite["links"]) == GROUPS.keys(), "incomplete reference suite")
    require(rt["schema"] == solver["schema"] == 1 and rt["target"] == solver["target"] == cpp.TARGET
            and rt["revision"] == cpp.REVISION and solver["revision"] == sat.REV
            and solver["tarball"] == sat.CADICAL_SHA256
            and rt["options"] == cpp.OPTIONS and rt["assembler"] == solver["assembler"] == AS_FLAGS,
            "unexpected runtime or solver")
    required = {k: role for k, (role, _) in cpp.sources().items() if role != "include"}
    require(len(required) == 77 and set(rt["units"]) == required.keys(), "wrong runtime source list")
    groups = {kind: {} for kind in LIBRARIES}
    units = []

    def add(key, role, name, h):
        require(re.fullmatch(r"[a-f0-9]{64}", h), "wrong object checksum")
        if role in groups:
            group = groups[role]
            require(name == ("s" if role == "solver" else "u")+f"{len(group):03}.o", "wrong member order")
            group[name] = h
        units.append((key, role, name, h))

    for key, role in required.items():
        item = rt["units"][key]
        if role == "shell":
            require(item["member"] == cpp.SHELL[key] and rt["files"][cpp.SHELL[key]] ==
                    item["direct_sha256"], "wrong shell object")
        add("lean/"+key+".s", role, item["member"], item["direct_sha256"])
    for key in sat.library_units(solver["units"]):
        require(re.fullmatch(r"src/[\w-]+\.(cpp|c)", key), "bad solver name")
        item = solver["units"][key]
        require(item["source"] == key and item["options"] == sat.flags(key)
                and item["hashes"]["code.s"] == suite["assembly"]["cadical/"+key+".s"]
                and item["hashes"]["code.o"] == item["direct_sha256"], "wrong solver unit")
        add("cadical/"+key+".s", "solver", item["member"], item["direct_sha256"])
    require(len(solver["units"]) == 92 and groups["solver"][solver["units"]["src/logging.cpp"]["member"]]
            == sat.EMPTY_LOG, "bad solver inventory")
    for key, folder in EXTRAS.items():
        h = suite["links"][folder]["files"][key+".o"]
        require(suite["assembly"]["entries/"+key+".s"] == suite["links"][folder]["files"][key+".s"],
                "wrong entry assembly")
        add("entries/"+key+".s", "entry", key+".o", h)
    files = {name: rt["files"][name] for name in cpp.LIBRARIES.values()}
    files[sat.NAME] = solver["files"][sat.NAME]
    for folder, name in GROUPS.items():
        ref = suite["links"][folder]
        require(ref["executable"] == name+".exe" and ref["target"] == cpp.TARGET
                and ref["archive_sha256"] == suite["native"] and ref["runtime"] == files
                and ref["cpp_build_sha256"] == digest(canonical(rt))
                and ref["solver_build_sha256"] == digest(canonical(solver))
                and ref["files"]["utf8.o"] == units[-1][3] and ref["linked"] >= ref["required"] > 0,
                "inconsistent link inputs: " + folder)
    require(set(suite["assembly"]) == {row[0] for row in units} and
            set(suite["notices"]) == set(DATA[3:]), "incorrect source set")
    return units, groups, files


def inspect(z):
    rt, solver, suite = (json.loads(z.read(k)) for k in DATA[:3])
    units, groups, files = plan(rt, solver, suite)
    keys = set(DATA) | suite["assembly"].keys()
    require(len(z.namelist()) == len(keys) and set(z.namelist()) == keys, "unexpected ZIP entries")
    for k in DATA[3:]:
        require(digest(z.read(k)) == suite["notices"][k], "changed license")
    for key, h in suite["assembly"].items():
        require(digest(z.read(key)) == h, "changed assembly: " + key)
    return units, groups, files


def pack(args):
    runtime, solver, build, native = (p.resolve(strict=True) for p in
                                      (args.runtime, args.solver, args.build, args.native))
    out = args.out.resolve()
    require(not out.exists() and all(not out.is_relative_to(p) for p in (runtime, solver, build, native)),
            "use a new separate archive")
    meta, _ = verify(native, "windows")
    rt, sat_meta = cpp.verify(runtime, meta["headers"]), sat.verify(solver)
    links = {}
    for folder, name in GROUPS.items():
        data = json.loads((build/folder/"LINK.json").read_bytes())
        for f in (name+".exe", "LINKED.tsv", "IMPORTS.txt"):
            require(hash_path(build/folder/f) == data["files"][f], "wrong reference for " + f)
        links[folder] = data
    out.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        path = Path(tmp) / "runtime.zip"
        with zipfile.ZipFile(runtime/"Runtime.zip") as r, zipfile.ZipFile(solver/sat.BUNDLE) as s, \
                zipfile.ZipFile(path, "x") as z:
            code = {"lean/"+k+".s": r.read(k+".s") for k in rt["units"]}
            code.update({"cadical/"+k+".s": s.read(k+"/code.s") for k in sat_meta["units"]})
            for key, folder in EXTRAS.items():
                data = (build/folder/(key+".s")).read_bytes()
                require(digest(data) == links[folder]["files"][key+".s"], "changed " + key)
                code["entries/"+key+".s"] = data
            notices = {k: r.read(k) for k in DATA[4:7]}
            notices["LICENSE"] = (cpp.HERE.parent/"LICENSE").read_bytes()
            notices[DATA[-1]] = (native/"LICENSES/mathlib/mathlib/LICENSE").read_bytes()
            suite = dict(schema=1, links=links, native=meta["archive_sha256"],
                         assembly={k: digest(v) for k, v in code.items()},
                         notices={k: digest(v) for k, v in notices.items()})
            entry(z, "SUITE.json", canonical(suite))
            entry(z, "RUNTIME.json", canonical(rt))
            entry(z, "SOLVER.json", canonical(sat_meta))
            for k, data in sorted({**code, **notices}.items()):
                entry(z, k, data)
        with zipfile.ZipFile(path) as z:
            units, _, _ = inspect(z)
        path.rename(out)
    print("Verified", len(units), "Windows assembly inputs,", hash_path(out), flush=True)


def verify_support(root):
    rt, solver, suite = (json.loads((root/k).read_bytes()) for k in DATA[:3])
    units, groups, files = plan(rt, solver, suite)
    for name in DATA[3:]:
        require(hash_path(root/name) == suite["notices"][name], "changed license")
    for kind, name in LIBRARIES.items():
        require(hash_path(root/name) == files[name], "different library: " + name)
        empty = {solver["units"]["src/logging.cpp"]["member"]} if kind == "solver" else set()
        with (root/name).open("rb") as f:
            audit_archive(f, groups[kind], unindexed=empty)
    for _, role, name, h in units:
        if role not in groups:
            require(hash_path(root/name) == h, "different driver: " + name)
    return rt, suite


def assemble(args, ctx, dest):
    src = args.archive.resolve(strict=True)
    require(not src.is_relative_to(dest), "choose a separate output")
    if args.sha256:
        require(hash_path(src) == args.sha256, "wrong archive checksum")
    with zipfile.ZipFile(src) as z, tempfile.TemporaryDirectory(dir=dest.parent) as td:
        units, groups, _ = inspect(z)
        out = Path(td) / "support"
        out.mkdir()
        for name in DATA:
            (out/name).parent.mkdir(parents=True, exist_ok=True)
            (out/name).write_bytes(z.read(name))

        def recover(row):
            key = row[0]
            raw = run(ctx, out, "clang", ["-cc1as", "-triple", cpp.TARGET, *AS_FLAGS, "-", "-o", "-"],
                      z.read(key))
            obj = normalize(raw, "windows")
            require(digest(obj) == row[3], "different COFF object: " + key)
            return obj

        with ExitStack() as files:
            streams = {k: files.enter_context((out/n).open("xb")) for k, n in LIBRARIES.items()}
            for stream in streams.values():
                stream.write(b"!<arch>\n")
            for i, (row, obj) in enumerate(zip(units, ordered(units, args.jobs, recover)), 1):
                _, role, member, _ = row
                if role in groups:
                    write_member(streams[role], member, obj)
                else:
                    (out/member).write_bytes(obj)
                if i % 20 == 0:
                    print("Assembled", i, flush=True)
        for name in LIBRARIES.values():
            run(ctx, out, "llvm-ar", ["--format=gnu", "sD", name])
        verify_support(out)
        out.rename(dest)
    print("Reassembled", len(units), "COFF objects, three libraries and seven entry/support objects")


def check_result(dst, reference):
    output = json.loads((dst/"LINK.json").read_bytes())
    require(output == reference, "wrong link record")
    names = (reference["executable"], "LINKED.tsv", "IMPORTS.txt")
    for name in names:
        require(hash_path(dst/name) == reference["files"][name], "changed result: " + name)


def link(args, ctx, dest):
    native = args.native.resolve(strict=True)
    support = args.support.resolve(strict=True)
    require(not dest.is_relative_to(native) and not dest.is_relative_to(support), "use a separate output")
    rt, suite = verify_support(support)
    meta, rows = verify(native, "windows")
    require(meta["headers"] == rt["headers"] and meta["archive_sha256"] == suite["native"],
            "wrong module library")
    archive = native / "libLeanAsm.a"
    dest.mkdir(exist_ok=args.resume)
    for folder, name in GROUPS.items():
        if args.program not in ("all", name):
            continue
        ref = suite["links"][folder]
        dst = dest/folder
        if dst.exists():
            require(args.resume and not dst.is_symlink() and dst.resolve().is_relative_to(dest),
                    "use a new program folder")
            check_result(dst, ref)
            print(name, "verified existing result", flush=True)
            continue
        with tempfile.TemporaryDirectory(dir=dest) as td:
            tmp = Path(td)
            out = tmp/"program"
            out.mkdir()
            extra = []
            if name == "lean":
                driver = support/"lean.o"
                extra.append(support/"shell.o")
            elif name in PROGRAMS:
                driver = native/"programs"/(name+".o")
            else:
                driver = support/(name+".o")
                if name == "ReplayModules":
                    extra.append(support/"replay_budget.o")
            extra.append(support/"utf8.o")
            if name == "lean":
                symbols = run(ctx, out, "llvm-nm", ["--defined-only", "-g", "--just-symbol-name", archive])
                count = make_exports(symbols, rows, out/"frontend.def")
                require(count == ref["exports_requested"], "different interpreter exports")
                extra.append("frontend.def")
            exe = name+".exe"
            run(ctx, out, "clang++", ["--target="+cpp.TARGET, "-fuse-ld=lld", "-static", "-o", exe,
                    "-Wl,--stack,104857600", "-Wl,--gc-sections", "-Wl,--no-insert-timestamp",
                    "-Wl,-Map,program.map", driver, archive, *(support/k for k in LIBRARIES.values()),
                    *("-l"+s for s in LIBS), *extra])
            require(hash_path(out/exe) == ref["files"][exe], "different executable: " + exe)
            expected, linked = map_modules(out/"program.map", rows, ref["roots"])
            require(len(expected) == ref["required"] and len(linked) == ref["linked"], "different link graph")
            table = "module\tin_import_graph\n"+"".join(
                f"{k}\t{int(k in expected)}\n" for k in sorted(linked))
            (out/"LINKED.tsv").write_bytes(table.encode())
            (out/"IMPORTS.txt").write_bytes(run(ctx, out, "llvm-readobj", ["--coff-imports", exe]))
            (out/"LINK.json").write_bytes(canonical(ref))
            check_result(out, ref)
            # Retain only the executable, the reference record and both checked reports.
            result = tmp/"result"
            result.mkdir()
            for k in (exe, "LINKED.tsv", "IMPORTS.txt", "LINK.json"):
                (out/k).rename(result/k)
            result.rename(dst)
            print(exe, ref["files"][exe], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    p = modes.add_parser("pack")
    for key in ("runtime", "solver", "native", "build", "out"):
        p.add_argument("--"+key, type=Path, required=True)
    for mode in ("assemble", "link"):
        p = modes.add_parser(mode)
        for key in ("clang-dir", "out"):
            p.add_argument("--"+key, type=Path, required=True)
        p.add_argument("--reserve-mib", type=int, default=8192)
        if mode == "assemble":
            p.add_argument("archive", type=Path)
            p.add_argument("--sha256")
            p.add_argument("--jobs", type=int, default=2)
        else:
            p.add_argument("--native", type=Path, required=True)
            p.add_argument("--support", type=Path, required=True)
            p.add_argument("--program", choices=["all", *GROUPS.values()], default="all")
            p.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.mode == "pack":
        pack(args)
        return
    require(os.name == "nt" and 0 <= args.reserve_mib <= 1048576, "use Windows with a valid memory limit")
    tools = args.clang_dir.resolve(strict=True)
    dst = args.out.resolve()
    require(not dst.is_relative_to(tools.parent), "separate output from the toolchain")
    dst.parent.mkdir(parents=True, exist_ok=True)
    if args.mode == "assemble":
        require(not dst.exists() and 1 <= args.jobs <= 16, "new output and 1 to 16 workers required")
        assemble(args, (tools, args.reserve_mib), dst)
    else:
        link(args, (tools, args.reserve_mib), dst)


if __name__ == "__main__":
    main()
