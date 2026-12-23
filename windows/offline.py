#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Assemble and verify an offline, local testing kit for modern Windows x64."""
import argparse
from collections import Counter
import json
from pathlib import Path
import tempfile
import zipfile

from link_assembly import HERE, canonical, digest, hash_path, require, verify
import cpp_archive
from assembly_export import entry

PROGRAMS = {
    "shell": "lean.exe", "lake": "lake.exe", "ir": "leanir.exe",
    "checker": "leanchecker.exe", "export": "leanexport.exe", "everything": "Everything.exe",
}
EXAMPLES = ("Identity", "Rejected", "Probe", "Everything")
PARTS = (".olean", ".ilean", ".ir", ".ir.sig", ".olean.private", ".olean.server")
CLANG_LICENSES = ("compiler-rt", "crt", "headers", "libc++", "libc++-runtime", "libunwind",
                  "libuv", "openssl", "libwinpthread", "winpthreads")


def module_files(rows, tc, ml, rebuilt=False):
    library = tc / "lib/lean"
    for mod, kind, pkg, *_ in rows:
        if kind == "sdk":
            base, root = library, tc
        elif rebuilt:
            base, root = ml / "lib/lean", ml
        else:
            project = ml if kind == "mathlib" else ml / ".lake/packages" / pkg
            base, root = project / ".lake/build/lib/lean", ml
        key = mod.replace(".", "/")
        for ext in PARTS:
            file = base / (key + ext)
            if not file.is_file() and ext not in (".olean", ".ilean"):
                continue
            require(file.is_file() and file.resolve().is_relative_to(root), "missing/external " + key + ext)
            yield "lib/lean/" + key + ext, file


def assemble(args, dst):
    tc, ml, native, rt, build, clang = [p.resolve(strict=True) for p in
                                        (args.toolchain, args.mathlib, args.native, args.runtime,
                                         args.build, args.clang_dir)]
    meta, rows = verify(native, "windows")
    runtime = cpp_archive.verify(rt, meta["headers"])
    require(len(rows) == 12120 and meta["closure"]["Mathlib"] == 11542, "need the complete snapshot")
    inventory, names = {}, set()

    def put(name, data):
        require(name.casefold() not in names and (dst / name).resolve().is_relative_to(dst),
                "invalid or duplicate output " + name)
        names.add(name.casefold())
        path = dst / name
        path.parent.mkdir(exist_ok=True, parents=True)
        with path.open("xb") as f:
            f.write(data)
        inventory[name] = digest(data)

    def copy_tree(folder, prefix):
        for p in sorted(folder.rglob("*")):
            if p.is_file():
                require(p.resolve().is_relative_to(folder), "external file in license tree")
                put(prefix + "/" + p.relative_to(folder).as_posix(), p.read_bytes())

    solver_hash = None
    if args.solver:
        import solver_archive
        solver = args.solver.resolve(strict=True)
        solver_spec = solver_archive.verify(solver)
        data = (solver / "SOLVER.json").read_bytes()
        solver_hash = digest(data)
        put("reports/SOLVER.json", data)
    for name, target in PROGRAMS.items():
        folder = build / name
        data = (folder / "LINK.json").read_bytes()
        info = json.loads(data)
        require(meta["archive_sha256"] == info["archive_sha256"] and
                hash_path(rt / "RUNTIME.json") == info["cpp_build_sha256"], "different link inputs")
        require(all(info["runtime"][n] == runtime["files"][n] for n in cpp_archive.LIBRARIES.values()),
                "different runtime")
        require(info.get("solver_build_sha256") == solver_hash, "different solver build")
        if solver_hash is not None:
            require(info["runtime"]["libcadical.a"] == solver_spec["files"]["libcadical.a"],
                    "different solver library")
        exe = info["executable"]
        require(Path(exe).name == exe and exe.lower().endswith(".exe"), "wrong program name")
        binary = (folder / exe).read_bytes()
        require(digest(binary) == info["files"][exe], "changed program " + exe)
        put("bin/" + target, binary)
        put("reports/" + name + ".json", data)
        for file in ("IMPORTS.txt", "LINKED.tsv"):
            data = (folder / file).read_bytes()
            require(digest(data) == info["files"][file], "changed report")
            put("reports/" + name + "-" + file, data)
        del binary
    for name in EXAMPLES:
        file = name + ".lean"
        put("examples/" + file, (HERE.parent / "tests/export" / file).read_bytes())
    put("examples/Solver.lean", (HERE.parent / "tests/export/Solver.lean").read_bytes())
    # Both execution modes write LF. FINDSTR /X on Windows requires CRLF.
    put("examples/Solver.expected", b"UNSAT SAT SAT UNSAT\n")
    put("Offline-Test.cmd", (HERE / "Offline-Test.cmd").read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    put("README.txt", (HERE / "Offline-Guide.txt").read_bytes())
    put("LICENSES/LeanAsm/LICENSE", (HERE.parent / "LICENSE").read_bytes())
    put("reports/NATIVE.json", (native / "NATIVE.json").read_bytes())
    put("reports/RUNTIME.json", (rt / "RUNTIME.json").read_bytes())
    copy_tree(native / "LICENSES", "LICENSES/modules")
    with zipfile.ZipFile(rt / "Runtime.zip") as z:
        for key in z.namelist():
            if key.startswith("LICENSES/"):
                put(key, z.read(key))
    for name in CLANG_LICENSES:
        copy_tree(clang.parent / "share/licenses" / name, "LICENSES/clang64/" + name)
    counts = Counter()
    if args.rebuilt:
        from rebuild_mathlib import rebuilt_inputs
        origin, expected = rebuilt_inputs(tc, ml, native)
    for i, (key, file) in enumerate(module_files(rows, tc, ml, args.rebuilt), 1):
        data = file.read_bytes()
        if args.rebuilt:
            require(expected.pop(file, None) == digest(data), "changed source-stage output: " + key)
        put(key, data)
        counts[key[key.index("."):]] += 1
        if i % 2000 == 0:
            print(i, "module files", flush=True)
    require(counts[".olean"] == len(rows), "incomplete module inventory")
    summary = dict(schema=1, revision=cpp_archive.REVISION, programs=PROGRAMS,
                   modules=len(rows), metadata=dict(counts), files=inventory)
    if args.rebuilt:
        require(not expected, "omitted source-stage artifacts")
        summary["source_rebuild"] = origin
    if solver_hash:
        summary["solver_build_sha256"] = solver_hash
    (dst / "OFFLINE.json").write_bytes(canonical(summary))
    print(dict(counts), "files", len(inventory), flush=True)
    return summary


def validate(summary):
    files = summary["files"]
    require(summary["schema"] == 1 and summary["revision"] == cpp_archive.REVISION and
            summary["programs"] == PROGRAMS and summary["modules"] == 12120, "wrong offline kit")
    require(len({n.casefold() for n in files}) == len(files), "case-insensitive filename collision")
    require({n for n in files if n.lower().endswith((".dll", ".exe"))} ==
            {"bin/" + f for f in PROGRAMS.values()}, "unexpected program inventory")
    for n in files:
        require(n and "\\" not in n and ":" not in n and not {"", ".", ".."}.intersection(n.split("/")),
                "bad file path")
    require(summary.get("solver_build_sha256") == files.get("reports/SOLVER.json"),
            "inconsistent solver manifest")
    if summary.get("solver_build_sha256"):
        require({"examples/Solver.lean", "LICENSES/CaDiCaL/LICENSE"} <= files.keys(),
                "missing solver test or license")
    counts = Counter(n[n.index("."):] for n in files if n.startswith("lib/lean/"))
    require(counts == summary["metadata"] and counts[".olean"] == 12120, "wrong module counts")


def check_zip(path):
    with zipfile.ZipFile(path) as z:
        summary = json.loads(z.read("OFFLINE.json"))
        validate(summary)
        names = z.namelist()
        require(len(names) == len(set(names)) and set(names) == {"OFFLINE.json", *summary["files"]},
                "archive inventory mismatch")
        for i, (key, h) in enumerate(summary["files"].items(), 1):
            require(digest(z.read(key)) == h, "bad ZIP content " + key)
            if i % 10000 == 0:
                print("verified", i, flush=True)
    print("Verified", len(names), "ZIP entries", hash_path(path), flush=True)


def pack(source, archive):
    require(not archive.exists() and not archive.is_relative_to(source), "choose a new external ZIP")
    data = (source / "OFFLINE.json").read_bytes()
    summary = json.loads(data)
    validate(summary)
    archive.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=archive.parent) as td:
        temp = Path(td) / "kit.zip"
        with zipfile.ZipFile(temp, "x", allowZip64=True) as z:
            entry(z, "OFFLINE.json", data)
            for i, (key, h) in enumerate(summary["files"].items(), 1):
                file = source / key
                require(file.resolve().is_relative_to(source), "external file " + key)
                content = file.read_bytes()
                require(digest(content) == h, "changed file " + key)
                entry(z, key, content)
                if i % 5000 == 0:
                    print("packed", i, flush=True)
        check_zip(temp)
        temp.rename(archive)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", type=Path, help="assemble into a new folder")
    group.add_argument("--pack", type=Path, help="pack a previously assembled folder")
    group.add_argument("--verify", type=Path, help="read back an existing ZIP")
    parser.add_argument("--archive", type=Path, help="ZIP destination")
    parser.add_argument("--solver", type=Path, help="verified solver library used by all programs")
    parser.add_argument("--rebuilt", action="store_true",
                        help="--toolchain and --mathlib are completed rebuild_sdk and rebuild_mathlib stages")
    inputs = ("native", "toolchain", "mathlib", "runtime", "build", "clang-dir")
    for name in inputs:
        parser.add_argument("--" + name, type=Path)
    args = parser.parse_args()
    if args.rebuilt and not args.out:
        parser.error("--rebuilt requires --out")
    if args.verify:
        check_zip(args.verify)
        return
    if args.pack:
        if not args.archive:
            parser.error("--pack needs --archive")
        source = args.pack.resolve(strict=True)
    else:
        source = args.out.resolve()
        require(not source.exists(), "choose a new directory")
        for name in inputs:
            p = getattr(args, name.replace("-", "_"))
            if not p:
                parser.error("missing --" + name)
            require(not source.is_relative_to(p.resolve()), "keep output outside input folders")
        if args.solver:
            require(not source.is_relative_to(args.solver.resolve()), "choose an output outside the solver")
        source.parent.mkdir(exist_ok=True, parents=True)
        with tempfile.TemporaryDirectory(dir=source.parent) as td:
            dst = Path(td) / "kit"
            dst.mkdir()
            summary = assemble(args, dst)
            validate(summary)
            dst.rename(source)
    if args.archive:
        pack(source, args.archive.resolve())


if __name__ == "__main__":
    main()
