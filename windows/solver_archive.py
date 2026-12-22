#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Rebuild all 92 CaDiCaL library members through assembly for Windows x64."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

from cpp_archive import (AS_FLAGS, CADICAL as HEADER, FLAGS, TARGET, audit_archive, canonical, digest,
                         entry, hash_path, normalize, require, round_trip_assembly, write_member)
from cadical_source import CADICAL, CADICAL_SHA256, REV, library_units, source_files
from rebuild_sdk import wait_memory

NAME = "libcadical.a"
BUNDLE = "CaDiCaL-Windows-x64.zip"
# No LOGGING in this build. The normalized object has empty .text/.data/.bss
# and one .debug$S section, with no external definitions for llvm-ar to index.
EMPTY_LOG = "81bbad8086b0debc6db394577998c8670d1ef26694c299a20189f6b421cffaf5"
OPTIONS = ["--target=" + TARGET, *FLAGS, "-fno-addrsig", "-DNDEBUG", "-DNBUILD", "-DNTRACING",
           "-DWIN32_LEAN_AND_MEAN", "-DNOMINMAX", "-DNUNLOCKED"]
DATE = '-DDATE="unspecified"'
FILES = ("clang.s", "code.s", "code.o", "code.disasm.txt")


def command(tools, cwd, reserve, tool, *args):
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC") if k in os.environ}
    env.update(PATH=str(tools) + os.pathsep + str(Path(env["SystemRoot"]) / "System32"),
               HOME=str(cwd), TEMP=str(cwd), TMP=str(cwd), TMPDIR=str(cwd), LC_ALL="C")
    wait_memory(reserve)
    p = subprocess.run([tools / (tool + ".exe"), *args], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                       capture_output=True, timeout=2400,
                       creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW)
    if p.returncode:
        raise RuntimeError(f"{tool} exited {p.returncode}: {p.stderr[:1600]!r}")
    return p.stdout


def flags(key):
    return [*OPTIONS, *(["-std=c++20"] if key.endswith(".cpp") else []),
            *([DATE] if key == "src/version.cpp" else [])]


def check_unit(key, row, files):
    require(set(files) == set(FILES) and row["source"] == key and row["options"] == flags(key)
            and row["hashes"] == {k: digest(b) for k, b in files.items()}, "changed outputs: " + key)
    fixed, handlers, jumps = round_trip_assembly(files["clang.s"])
    require(fixed == files["code.s"] and handlers == row["handlers"] and jumps == row["jumps"]
            and b".intel_syntax noprefix" in fixed, "assembly corrections differ: " + key)
    obj = files["code.o"]
    require(normalize(obj, "windows") == obj and digest(obj) == row["direct_sha256"] and
            b"file format coff-x86-64" in files["code.disasm.txt"], "invalid COFF: " + key)


def compile_one(root, tools, key, reserve):
    dest = root / "units" / Path(key).stem
    if dest.exists():
        row = json.loads((dest / "UNIT.json").read_bytes())
        check_unit(key, row, {n: (dest / n).read_bytes() for n in FILES})
        return row
    with tempfile.TemporaryDirectory(dir=root / "units") as td:
        job = Path(td) / "job"
        job.mkdir()
        unit = "input" + Path(key).suffix
        (job / unit).write_bytes((root / key).read_bytes())
        cc = "clang++" if key.endswith(".cpp") else "clang"
        opts = [*flags(key), "-I", root / "src", "-ffile-prefix-map=" + str(root) + "=cadical",
                "-ffile-prefix-map=" + str(tools.parent) + "=clang"]

        def run(tool, *args):
            return command(tools, job, reserve, tool, *args)

        run(cc, *opts, "-S", "-masm=intel", unit, "-o", "clang.s")
        fixed, handlers, jumps = round_trip_assembly((job / "clang.s").read_bytes())
        (job / "code.s").write_bytes(fixed)
        run("clang", "-cc1as", "-triple", TARGET, *AS_FLAGS, "code.s", "-o", "code.o")
        run(cc, *opts, "-c", unit, "-o", "direct.o")
        obj = normalize((job / "code.o").read_bytes(), "windows")
        direct = normalize((job / "direct.o").read_bytes(), "windows")
        require(obj == direct, "reassembly differs for " + key)
        (job / "code.o").write_bytes(obj)
        listing = run("llvm-objdump", "-dr", "--x86-asm-syntax=intel", "code.o")
        (job / "code.disasm.txt").write_bytes(listing)
        files = {n: (job / n).read_bytes() for n in FILES}
        for path in (root, tools.parent):
            require(not any(str(path).encode() in b or path.as_posix().encode() in b for b in files.values()),
                    "embedded build path")
        row = dict(source=key, options=flags(key), direct_sha256=digest(direct), jumps=jumps,
                   handlers=handlers, hashes={name: digest(b) for name, b in files.items()})
        check_unit(key, row, files)
        (job / "UNIT.json").write_bytes(canonical(row))
        job.rename(dest)
        return row


def verify(folder):
    spec = json.loads((folder / "SOLVER.json").read_bytes())
    require(spec["schema"] == 1 and spec["target"] == TARGET and spec["revision"] == REV and
            spec["tarball"] == CADICAL_SHA256 and spec["assembler"] == AS_FLAGS, "different solver build")
    require(spec["files"] == {n: hash_path(folder / n) for n in (NAME, BUNDLE)}, "changed solver files")
    members = {}
    with zipfile.ZipFile(folder / BUNDLE) as z:
        sources = source_files(z.read(CADICAL))
        keys = library_units(sources)
        require(digest(sources["src/cadical.hpp"].replace(b"\r\n", b"\n")) == HEADER and
                sources["LICENSE"] == z.read("LICENSE"), "incorrect solver sources or license")
        require(spec["options"] == {key: flags(key) for key in keys}, "different solver build options")
        require(set(keys) == set(spec["units"]) and json.loads(z.read("BUILD.json")) ==
                {k: v for k, v in spec.items() if k != "files"}, "bad solver inventory")
        wanted = {CADICAL, "LICENSE", "BUILD.json"}
        for i, key in enumerate(keys):
            row = spec["units"][key]
            names = {n: key + "/" + n for n in FILES}
            wanted.update(names.values())
            check_unit(key, row, {n: z.read(f) for n, f in names.items()})
            require(row["member"] == f"s{i:03}.o", "wrong solver archive member")
            members[row["member"]] = row["direct_sha256"]
        require(len(z.namelist()) == len(wanted) and set(z.namelist()) == wanted, "unexpected solver ZIP")
    log = spec["units"]["src/logging.cpp"]["member"]
    require(members[log] == EMPTY_LOG, "unexpected logging object")
    with (folder / NAME).open("rb") as stream:
        audit_archive(stream, members, unindexed={log})
    print("Verified", len(members), "CaDiCaL COFF units", spec["files"][NAME], flush=True)
    return spec


def build(args):
    source, tools = args.source.resolve(strict=True), args.clang_dir.resolve(strict=True)
    root, out = args.work.resolve(), args.out.resolve()
    require(os.name == "nt" and 1 <= args.jobs <= 12 and 0 <= args.reserve_mib <= 1048576,
            "use Windows x64 and valid resource limits")
    require(not out.exists() and not out.is_relative_to(root) and not root.is_relative_to(out)
            and all(not source.is_relative_to(p) and not p.is_relative_to(tools.parent)
                    for p in (root, out)), "use separate source, workspace and output paths")
    tarball = source.read_bytes()
    sources = source_files(tarball)
    keys = library_units(sources)
    root.mkdir(exist_ok=True, parents=True)
    (root / "units").mkdir(exist_ok=True)
    (root / "src").mkdir(exist_ok=True)
    version = command(tools, root, args.reserve_mib, "clang++", "--version").decode().splitlines()[0]
    spec = dict(schema=1, target=TARGET, revision=REV, tarball=CADICAL_SHA256, assembler=AS_FLAGS,
                clang=version, options={key: flags(key) for key in keys})
    for key, data in {"INPUTS.json": canonical(spec), **sources}.items():
        p = root / key
        require(p.resolve().is_relative_to(root), "external file in workspace")
        if not p.exists():
            with p.open("xb") as f:
                f.write(data)
        require(p.read_bytes() == data, "use fresh workspace: " + key)
    require({p.name for p in (root / "src").iterdir()} ==
            {key[4:] for key in sources if key.startswith("src/")}, "unexpected solver sources")
    units = {}
    with ThreadPoolExecutor(args.jobs) as pool:
        jobs = [(key, pool.submit(compile_one, root, tools, key, args.reserve_mib)) for key in keys]
        failures = []
        for i, (key, task) in enumerate(jobs):
            try:
                row = task.result()
            except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as err:
                failures.append(key)
                print("FAILED", key, str(err)[:1200], flush=True)
                continue
            units[key] = dict(row, member=f"s{i:03}.o")
            print(i + 1, key, "verified", flush=True)
        require(not failures, "failed solver inputs: " + ", ".join(failures))
    spec["units"] = units
    out.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        target = Path(tmp) / "result"
        target.mkdir()
        with zipfile.ZipFile(target / BUNDLE, "x") as z, (target / NAME).open("xb") as a:
            a.write(b"!<arch>\n")
            entry(z, CADICAL, tarball)
            entry(z, "LICENSE", sources["LICENSE"])
            entry(z, "BUILD.json", canonical(spec))
            for key, row in units.items():
                path = root / "units" / Path(key).stem
                for name in sorted(row["hashes"]):
                    entry(z, key + "/" + name, (path / name).read_bytes())
                write_member(a, row["member"], (path / "code.o").read_bytes())
        command(tools, target, args.reserve_mib, "llvm-ar", "--format=gnu", "sD", NAME)
        spec["files"] = {n: hash_path(target / n) for n in (NAME, BUNDLE)}
        (target / "SOLVER.json").write_bytes(canonical(spec))
        verify(target)
        target.rename(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--verify", type=Path)
    for name in ("source", "clang-dir", "work", "out"):
        p.add_argument("--" + name, type=Path)
    p.add_argument("--reserve-mib", type=int, default=4096)
    p.add_argument("--jobs", type=int, default=2)
    options = p.parse_args()
    if options.verify:
        verify(options.verify)
    elif all((options.source, options.clang_dir, options.work, options.out)):
        build(options)
    else:
        p.error("choose --verify or supply --source --clang-dir --work --out")
