#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Rebuild the Windows x64 C++ parts of Lean through assembly, without CMake.

Inputs are trusted physical copies. No network, downloads, project build
scripts, Elan or installed leanc are used here. See RUNTIME.md.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from assembly_export import AS_FLAGS, FLAGS, TRIPLE, canonical, digest, entry, normalize, require
from native_archive import audit_archive, hash_path, write_member

REVISION = "d633083e56e123dccdbeb6ca4e392fa47ad54e5a"
CADICAL = "b7111690c61935b9c096d3701be59b3c3d26c555eab8e070f19eb2a97dc5d38c"
TARGET = TRIPLE["windows"]
OPTIONS = ["--target=" + TARGET, "-std=c++20", *FLAGS, "-fno-addrsig",
           "-DNDEBUG", "-DLEAN_WINDOWS", "-DLEAN_MULTI_THREAD", "-DLEAN_MMAP",
           "-DWIN32_LEAN_AND_MEAN", "-D__CLANG__", "-DLEAN_WIN_STACK_SIZE=104857600",
           "-DLEAN_BUILD_TYPE=Release", "-DLEAN_EXPORTING", "-DLEAN_CADICAL"]
LIBRARIES = {"core": "libLeanCoreAsm.a", "rt": "libLeanRuntimeAsm.a"}
SHELL = {"util/shell.cpp": "shell.o", "shell/lean.cpp": "lean.o"}
MANIFEST = HERE / "runtime-sources.tsv"
# A COFF exception handler's data must stay in the matching unwind section.
# For these Clang 23 COMDATs, spelling the .xdata section a second time
# can create a distinct section bearing the same name.
HANDLER = re.compile(
    rb"(\t\.seh_handlerdata\n)(\t\.section\t\.text[^\n]*\n)"
    rb"\t\.seh_endproc\n\t\.section\t\.xdata[^\n]*\n\t\.linkonce\tdiscard\n"
    rb"(.*?\2)", re.S)
JUMP = re.compile(rb"\trex64 jmp\tr(8|9|1[0-5])\b")


def round_trip_assembly(asm):
    def handler(m):
        require(b".seh_handlerdata" not in m[3] and b"GCC_except_table" in m[3],
                "unrecognized Windows exception data")
        return m[1] + m[3] + b"\t.seh_endproc\n"

    def tail(m):
        # 'rex64 jmp r9' otherwise becomes two REX prefixes (48 41 FF E1).
        # The original Win64 epilogue uses 49 FF E1, with W and B in one REX.
        reg = int(m[1])
        return f"\t.byte\t0x49,0xff,0x{0xe0 + reg - 8:x}    # rex.w jmp r{reg}".encode()

    fixed, handlers = HANDLER.subn(handler, asm.replace(b"\r\n", b"\n"))
    fixed, jumps = JUMP.subn(tail, fixed)
    return fixed, handlers, jumps


def sources():
    table = MANIFEST.read_text(encoding="ascii").splitlines()
    require(table[0] == "role\tpath\tsha256", "incorrect source table")
    result = {}
    for line in table[1:]:
        role, key, h = line.split("\t")
        require(role in {*LIBRARIES, "shell", "include"} and key not in result and
                re.fullmatch(r"[\w.-]+(/[\w.-]+)*", key) and ".." not in key and
                re.fullmatch(r"[0-9a-f]{64}", h), "invalid source row")
        result[key] = (role, h)
    require({k for k, (r, _) in result.items() if r == "shell"} == SHELL.keys(),
            "unexpected shell inputs")
    return result


def checked_text(path, h):
    data = path.read_bytes().replace(b"\r\n", b"\n")
    require(digest(data) == h, "source mismatch " + path.name)
    return data


def setup(args, workspace):
    src, cad = args.source.resolve(strict=True) / "src", args.cadical.resolve(strict=True)
    sdk = args.toolchain.resolve(strict=True) / "include/lean"
    files = {}
    for key, (_, h) in sources().items():
        files["src/" + key] = checked_text(src / key, h)
    files["cadical/cadical.hpp"] = checked_text(cad / "src/cadical.hpp", CADICAL)
    for name in ("LICENSE", "LICENSES"):
        files["LICENSES/Lean/" + name] = (src.parent / name).read_bytes()
    files["LICENSES/CaDiCaL/LICENSE"] = (cad / "LICENSE").read_bytes()
    headers = {p.relative_to(sdk).as_posix(): hash_path(p) for p in sorted(sdk.rglob("*.h"))}
    for name, h in headers.items():
        files["sdk/lean/" + name] = (sdk / name).read_bytes()
        require(digest(files["sdk/lean/" + name]) == h, "inconsistent input header")
    files["generated/githash.h"] = ('#define LEAN_GITHASH "' + REVISION + '"\n').encode()
    files["generated/icu.h"] = b"#include <unicode/ucal.h>\n#include <unicode/ustring.h>\n"
    # No installation-specific leanc search paths are embedded in this build.
    files["generated/ffi.cpp"] = re.sub(rb"@[A-Z_]+@", b"", files["src/util/ffi.cpp"])
    require(b"@LEANC" not in files["generated/ffi.cpp"], "unexpanded leanc configuration")
    for key, data in files.items():
        target = workspace / key
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(data)
    return files, headers


def command(tool, args, tools, cwd):
    path = tools / (tool + ".exe")
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC") if k in os.environ}
    env.update(PATH=str(tools) + os.pathsep + str(Path(env["SystemRoot"]) / "System32"),
               LC_ALL="C", HOME=str(cwd), TEMP=str(cwd), TMP=str(cwd), TMPDIR=str(cwd))
    return subprocess.run([path, *args], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, check=True, timeout=1800).stdout


def compile_one(index, key, workspace, tools):
    temp = workspace / f"job{index}"
    temp.mkdir()
    original = workspace / ("generated/ffi.cpp" if key == "util/ffi.cpp" else "src/" + key)
    (temp / "input.cpp").write_bytes(original.read_bytes())
    opts = [*OPTIONS, "-I", workspace / "generated", "-I", workspace / "src",
            "-I", workspace / "sdk", "-I", workspace / "cadical",
            "-ffile-prefix-map=" + str(workspace) + "=sources",
            "-ffile-prefix-map=" + str(tools.parent) + "=toolchain"]

    def run(*args):
        return command("clang++", args, tools, temp)

    run(*opts, "-S", "-masm=intel", "input.cpp", "-o", "clang.s")
    original_asm = (temp / "clang.s").read_bytes()
    asm, handlers, jumps = round_trip_assembly(original_asm)
    (temp / "code.s").write_bytes(asm)
    run("-cc1as", "-triple", TARGET, *AS_FLAGS, "code.s", "-o", "code.o")
    run(*opts, "-c", "input.cpp", "-o", "direct.o")
    obj, direct = [normalize((temp / n).read_bytes(), "windows") for n in ("code.o", "direct.o")]
    require(obj == direct, "COFF round trip mismatch in " + key)
    (temp / "code.o").write_bytes(obj)
    listing = command("llvm-objdump", ["-dr", "--x86-asm-syntax=intel", "code.o"], tools, temp)
    files = {key + ext: data for ext, data in [(".s", asm), (".o", obj), (".disasm.txt", listing)]}
    if asm != original_asm:
        files[key + ".clang.s"] = original_asm
    require(all(str(workspace).encode() not in data and workspace.as_posix().encode() not in data
                for data in files.values()), "unexpected workspace path " + key)
    return files, dict(handlers=handlers, jumps=jumps, direct_sha256=digest(direct))


def verify(folder, headers=None):
    meta = json.loads((folder / "RUNTIME.json").read_bytes())
    require(meta["target"] == TARGET and meta["revision"] == REVISION and meta["schema"] == 1,
            "wrong runtime build")
    require(headers is None or headers == meta["headers"], "different SDK headers")
    require(meta["options"] == OPTIONS and meta["assembler"] == AS_FLAGS, "wrong compiler options")
    files = meta["files"]
    require(set(files) == {*LIBRARIES.values(), *SHELL.values(), "Runtime.zip"},
            "invalid runtime inventory")
    for name, h in files.items():
        require(hash_path(folder / name) == h, "runtime file mismatch " + name)
    groups = {k: {} for k in LIBRARIES}
    expected = {k: r for k, (r, _) in sources().items() if r != "include"}
    with zipfile.ZipFile(folder / "Runtime.zip") as z:
        data = json.loads(z.read("BUILD.json"))
        require(data["units"] == meta["units"] and data["headers"] == meta["headers"],
                "runtime source and library metadata differ")
        require(len(z.namelist()) == len(set(z.namelist())) and
                set(z.namelist()) == {"BUILD.json", *data["inventory"]}, "inconsistent runtime ZIP")
        for key, h in data["inventory"].items():
            require(digest(z.read(key)) == h, "changed file in runtime ZIP " + key)
        for key, (_, h) in sources().items():
            require(data["inventory"]["src/" + key] == h, "unexpected input source " + key)
        require(data["inventory"]["cadical/cadical.hpp"] == CADICAL, "unexpected CaDiCaL header")
        for name, h in meta["headers"].items():
            require(data["inventory"]["sdk/lean/" + name] == h, "changed SDK header")
        require(meta["units"].keys() == expected.keys(), "wrong source units")
        for key, role in expected.items():
            row = meta["units"][key]
            asm = key + ".s"
            orig = key + ".clang.s"
            fixed, handlers, jumps = round_trip_assembly(z.read(orig if orig in data["inventory"] else asm))
            require(fixed == z.read(asm) and row["handlers"] == handlers and row["jumps"] == jumps,
                    "inconsistent assembly corrections " + key)
            obj = z.read(key + ".o")
            h = digest(obj)
            require(normalize(obj, "windows") == obj and h == row["direct_sha256"] and
                    key + ".disasm.txt" in data["inventory"], "invalid object or listing " + key)
            if role == "shell":
                require(row["member"] == SHELL[key] and files[SHELL[key]] == h, "wrong shell object")
            else:
                group = groups[role]
                require(row["member"] == f"u{len(group):03}.o", "wrong runtime member")
                group[row["member"]] = h
    for role, members in groups.items():
        with (folder / LIBRARIES[role]).open("rb") as f:
            audit_archive(f, members)
    print("Verified", len(expected), "C++ units,", sum(r["handlers"] for r in meta["units"].values()),
          "exception tables and", sum(r["jumps"] for r in meta["units"].values()), "tail jumps",
          flush=True)
    return meta


def generate(args):
    require(os.name == "nt", "use the Windows Clang/MinGW-w64 toolchain")
    dest = args.out.resolve()
    require(not dest.exists() and 1 <= args.jobs <= 16, "choose a new output and 1 to 16 workers")
    tools = args.clang_dir.resolve(strict=True)
    for path in (args.source, args.toolchain, args.cadical, tools.parent):
        require(not dest.is_relative_to(path.resolve()), "output must be outside the inputs")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        workspace, package = Path(td), Path(td) / "output"
        package.mkdir()
        files, headers = setup(args, workspace)
        tasks = [(k, r) for k, (r, _) in sources().items() if r != "include"]
        units, inventory = {}, {}
        summary = dict(schema=1, revision=REVISION, target=TARGET, headers=headers, options=OPTIONS,
                       assembler=AS_FLAGS, units=units,
                       clang=command("clang++", ["--version"], tools, workspace).decode().splitlines()[0])
        with zipfile.ZipFile(package / "Runtime.zip", "x") as z:
            def put(key, data):
                require(key not in inventory, "duplicate runtime ZIP entry")
                entry(z, key, data)
                inventory[key] = digest(data)

            for key, data in files.items():
                put(key, data)
            with ThreadPoolExecutor(args.jobs) as pool:
                jobs = [pool.submit(compile_one, i, key, workspace, tools)
                        for i, (key, _) in enumerate(tasks)]
                counts = {r: 0 for r in LIBRARIES}
                for i, ((key, role), job) in enumerate(zip(tasks, jobs)):
                    result, row = job.result()
                    for name, data in result.items():
                        put(name, data)
                    if role == "shell":
                        row["member"] = SHELL[key]
                        (package / SHELL[key]).write_bytes(result[key + ".o"])
                    else:
                        row["member"] = f"u{counts[role]:03}.o"
                        counts[role] += 1
                        with (package / LIBRARIES[role]).open("ab") as stream:
                            if stream.tell() == 0:
                                stream.write(b"!<arch>\n")
                            write_member(stream, row["member"], result[key + ".o"])
                    units[key] = row
                    print(i + 1, key, "verified", flush=True)
            entry(z, "BUILD.json", canonical(dict(**summary, inventory=inventory)))
        for library in LIBRARIES.values():
            command("llvm-ar", ["--format=gnu", "sD", library], tools, package)
        summary["files"] = {p.name: hash_path(p) for p in package.iterdir()}
        (package / "RUNTIME.json").write_bytes(canonical(summary))
        verify(package)
        package.rename(dest)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--verify", type=Path, help="verify an existing output only")
    ap.add_argument("--source", type=Path, help="Lean source root at the pinned revision")
    ap.add_argument("--cadical", type=Path, help="CaDiCaL rel-3.0.1 source root")
    ap.add_argument("--toolchain", type=Path, help="matching Lean SDK copy")
    ap.add_argument("--clang-dir", type=Path, help="Clang and LLVM bin directory")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--jobs", type=int, default=1)
    args = ap.parse_args()
    if args.verify:
        verify(args.verify)
    else:
        if not all((args.source, args.cadical, args.toolchain, args.clang_dir, args.out)):
            ap.error("specify all four inputs and --out, or use --verify")
        generate(args)


if __name__ == "__main__":
    main()
