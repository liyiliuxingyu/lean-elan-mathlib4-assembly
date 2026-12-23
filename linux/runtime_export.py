#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reassemble the upstream Lean runtime, solver and platform unit for x86-64 Linux."""
import argparse
import concurrent.futures as futures
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import zipfile

from runtime_inputs import canonical, digest, require, verify as verify_inputs

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "windows"))
import cpp_archive as cpp
from rebuild_sdk import hash_path, record, wait_memory
from assembly_export import normalize

TARGET = "x86_64-unknown-linux-musl"
PLATFORM_C = "e9b7ab1c377d6225d50bb154479368968c229bd9b567db3b007feb31800b383f"
PLATFORM = "Init/System/Platform.c"
COMMON = ["--target=" + TARGET, *cpp.FLAGS, "-fPIC", "-fno-addrsig", "-DNDEBUG"]
LEAN = ["-DLEAN_MULTI_THREAD", "-DLEAN_MMAP", "-D__CLANG__", "-DLEAN_BUILD_TYPE=Release",
        "-DLEAN_EXPORTING", "-DLEAN_CADICAL", "-include", "target.h"]
SOLVER = ["-DNBUILD", "-DNTRACING"]
# CaDiCaL provides a fallback on targets without closefrom. Its optional
# build banner otherwise reads the wall clock in each compiler invocation.
LOCAL_FLAGS = {"cadical/file.cpp": ["-DNCLOSEFROM"],
               "cadical/version.cpp": ['-DDATE="unspecified"']}
LIBS = {**cpp.LIBRARIES, "solver": "libCadicalAsm.a"}


def run(tools, cwd, name, args, reserve):
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC") if k in os.environ}
    native = str(Path(env["SystemRoot"]) / "System32") if os.name == "nt" else os.defpath
    env.update(PATH=str(tools)+os.pathsep+native, LC_ALL="C", HOME=str(cwd),
               TEMP=str(cwd), TMP=str(cwd), TMPDIR=str(cwd))
    if os.name == "nt":
        flags = subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW
    else:
        flags = 0
    program = tools / (name + (".exe" if os.name == "nt" else ""))
    for attempt in range(3):
        if os.name == "nt":
            wait_memory(reserve)
        try:
            p = subprocess.run([program, *args], env=env, cwd=cwd, stdin=subprocess.DEVNULL,
                               capture_output=True, timeout=3600, creationflags=flags)
        except OSError as e:
            if attempt == 2 or getattr(e, "winerror", None) not in (8, 14, 1455):
                raise
        else:
            # Windows can fail to start the tool before stderr is usable.
            if os.name != "nt" or p.returncode not in (0xC0000017, 0xC000012D, 0xC0000142):
                break
        if attempt < 2:
            print("Retrying", name, "after a Windows startup failure", flush=True)
            time.sleep(8)
    if p.returncode:
        raise RuntimeError(f"{name} {p.returncode}: {p.stderr[:2000]!r}")
    if p.stderr:
        with (cwd / "diagnostics.txt").open("ab") as f:
            f.write(p.stderr)
    return p.stdout


def flags(root, sdk, tools, kind, lang):
    sysroot = root / "sysroot"
    cxx = sysroot / "usr/include/c++/14.2.0"
    opts = [*COMMON, "--sysroot=" + str(sysroot)]
    if lang == "cpp":
        opts += ["-std=c++20", "-nostdinc++"]
        for folder in (cxx, cxx / "x86_64-alpine-linux-musl", cxx / "backward"):
            opts.extend(["-isystem", folder])
    if kind == "solver":
        opts += [*SOLVER, "-I", root / "cadical/src"]
    else:
        opts += [*LEAN, "-I", sdk / "generated", "-I", sdk / "src", "-I", sdk / "sdk",
                 "-I", sdk / "cadical"]
        if kind == "platform":
            opts.append("-ffreestanding")
    for path, alias in ((root, "inputs"), (sdk, "sources"), (tools.parent, "clang")):
        opts.append("-ffile-prefix-map=" + str(path) + "=" + alias)
    return opts


def sources(args, root, sdk):
    files, headers = cpp.setup(SimpleNamespace(source=args.source, cadical=root / "cadical",
                               toolchain=args.toolchain), sdk)
    keys = {}
    for name, (kind, _) in cpp.sources().items():
        if kind == "include":
            continue
        path = "generated/ffi.cpp" if name == "util/ffi.cpp" else "src/" + name
        keys["lean/" + name] = kind, files[path]
    require(len(keys) == 77, "different Lean runtime set")
    for p in sorted((root / "cadical/src").iterdir()):
        if p.suffix in (".c", ".cpp") and p.name not in ("cadical.cpp", "mobical.cpp"):
            keys["cadical/" + p.name] = "solver", p.read_bytes()
    require(len(keys) == 169, "unexpected solver library set")
    with zipfile.ZipFile(args.sdk) as z:
        meta = json.loads(z.read("BUILD.json"))
        data = z.read(PLATFORM)
        require(meta["platform"] == "linux" and meta["kind"] == "sdk"
                and meta["configuration"]["headers"] == headers and digest(data) == PLATFORM_C,
                "expected the corresponding Linux SDK export")
    keys[PLATFORM] = "platform", data
    target = ('#include <lean/version.h>\n#undef LEAN_PLATFORM_TARGET\n'
              f'#define LEAN_PLATFORM_TARGET "{TARGET}"\n').encode()
    (sdk / "generated/target.h").write_bytes(target)
    files["generated/target.h"] = target
    return keys, headers, digest(canonical({k: digest(v) for k, v in files.items()}))


def unit(ctx, index, key, kind, data):
    root, sdk, tools, out, reserve = ctx
    parent = out / "units"
    ident = f"u{index:03}"
    dst = parent / ident
    input_id = dict(name=key, kind=kind, source=digest(data))
    if key in LOCAL_FLAGS:
        input_id["local_flags"] = LOCAL_FLAGS[key]
    if dst.is_dir():
        row = json.loads((dst / "UNIT.json").read_bytes())
        require(row["input"] == input_id and row["id"] == ident, "stale unit " + ident)
        for item in ("code.s", "code.o", "code.disasm.txt"):
            require(hash_path(dst / item) == row["files"][item], "damaged unit " + ident)
        require(row["direct"] == row["files"]["code.o"], "object differs from direct build")
        return row, True
    with tempfile.TemporaryDirectory(prefix=ident + "-", dir=parent) as tmp:
        folder = Path(tmp) / "build"
        folder.mkdir()
        lang = key.rsplit(".", 1)[1]
        source = "input." + lang
        (folder / source).write_bytes(data)
        cc = "clang++" if lang == "cpp" else "clang"
        opts = flags(root, sdk, tools, kind, lang) + LOCAL_FLAGS.get(key, [])

        def invoke(tool, *argv):
            return run(tools, folder, tool, argv, reserve)

        invoke(cc, *opts, "-S", "-masm=intel", source, "-o", "code.s")
        asm = (folder / "code.s").read_bytes()
        require(b".intel_syntax noprefix" in asm, "non-Intel output")
        invoke("clang", "-cc1as", "-triple", TARGET, *cpp.AS_FLAGS, "code.s", "-o", "code.o")
        invoke(cc, *opts, "-c", source, "-o", "direct.o")
        actual = normalize((folder / "code.o").read_bytes(), "linux")
        direct = normalize((folder / "direct.o").read_bytes(), "linux")
        require(actual == direct, f"different ELF: {key} {len(actual)} vs {len(direct)}")
        report = invoke("llvm-objdump", "-dr", "--x86-asm-syntax=intel", "code.o")
        (folder / "code.disasm.txt").write_bytes(report)
        for path in (root, sdk, tools.parent):
            for token in (str(path).encode(), path.as_posix().encode()):
                require(token not in asm and token not in actual, "host path in " + key)
        row = dict(id=ident, input=input_id, direct=digest(direct),
                   files={"code.s": digest(asm), "code.o": digest(actual),
                          "code.disasm.txt": digest(report)})
        record(folder / "UNIT.json", row)
        folder.rename(dst)
    return row, False


def build(args):
    require(1 <= args.jobs <= 16 and 0 <= args.reserve_mib <= 1048576, "invalid resource limits")
    out = args.out.resolve()
    root, tools = (p.resolve(strict=True) for p in (args.inputs, args.clang_dir))
    for p in (root, tools.parent, args.source, args.toolchain, args.sdk):
        require(not out.is_relative_to(p.resolve()), "keep output outside all inputs")
    out.mkdir(exist_ok=True, parents=True)
    sdk = out / "sources"
    (out / "units").mkdir(exist_ok=True)
    inputs = verify_inputs(root)
    keys, headers, source_id = sources(args, root, sdk)
    config = dict(schema=1, revision=cpp.REVISION, target=TARGET, headers=headers,
                  input_manifest=digest(canonical(inputs)), sources=source_id, assembler=cpp.AS_FLAGS,
                  common=COMMON, lean=LEAN, solver=SOLVER,
                  clang=run(tools, out, "clang", ["--version"], args.reserve_mib).decode().splitlines()[0])
    spec = out / "CONFIG.json"
    if spec.exists():
        require(json.loads(spec.read_bytes()) == config, "build configuration changed")
    else:
        record(spec, config)
    ctx = root, sdk, tools, out, args.reserve_mib
    rows, errors = {}, {}
    print("Building", len(keys), "Linux units with", args.jobs, "workers", flush=True)
    prior = 0
    with futures.ThreadPoolExecutor(args.jobs) as pool:
        tasks = {pool.submit(unit, ctx, i, name, kind, data): name
                 for i, (name, (kind, data)) in enumerate(keys.items())}
        for i, done in enumerate(futures.as_completed(tasks), 1):
            name = tasks[done]
            try:
                rows[name], hit = done.result()
                prior += hit
            except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as e:
                errors[name] = str(e)
                print("ERROR", name, str(e)[:280], flush=True)
            if i == 1 or i % 10 == 0:
                print("Linux", i, "cached", prior, "failed", len(errors), flush=True)
    record(out / "errors.json", errors)
    require(not errors, "see errors.json, then rerun with the same inputs")
    outputs = {}
    for kind, name in LIBS.items():
        objects = [row["id"] + "/code.o" for _, row in sorted(rows.items())
                   if row["input"]["kind"] == kind]
        # Use distinct member names for deterministic archive symbol lookup.
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            copies = []
            for path in objects:
                target = Path(tmp) / (path.split("/")[0] + ".o")
                target.write_bytes((out / "units" / path).read_bytes())
                copies.append(target.name)
            run(tools, Path(tmp), "llvm-ar", ["rcsD", name, *copies], args.reserve_mib)
            (Path(tmp) / name).replace(out / name)
        outputs[name] = hash_path(out / name)
    for key, dest in {**{"lean/" + k: v for k, v in cpp.SHELL.items()}, PLATFORM: "platform.o"}.items():
        item = rows[key]
        (out / dest).write_bytes((out / "units" / item["id"] / "code.o").read_bytes())
        outputs[dest] = item["files"]["code.o"]
    record(out / "RUNTIME.json", dict(config=config, files=outputs, units=rows))
    print("Verified", len(rows), "Linux ELF objects and", len(outputs), "link inputs", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("inputs", "source", "toolchain", "sdk", "clang-dir", "out"):
        parser.add_argument("--" + option, required=True, type=Path)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--reserve-mib", type=int, default=4096)
    build(parser.parse_args())
