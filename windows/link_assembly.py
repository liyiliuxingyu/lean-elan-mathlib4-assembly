#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Link a Windows x64 Lean executable from a verified COFF assembly library.

Run only on trusted copies. Source compilation executes Lean elaboration and
module initializers. This tool does not run the executable it produces.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from assembly_export import AS_FLAGS, FLAGS, INIT, TRIPLE, canonical, digest, normalize, require
from native_archive import IMPORT, MAIN, PROGRAMS, dependencies, hash_path
from verify_native import verify

TRIPLE_WIN = TRIPLE["windows"]
LIBS = ("gmp uv icuin icuuc icudt ssl crypto userenv ws2_32 iphlpapi psapi shell32 ole32 "
        "uuid user32 advapi32 dbghelp bcrypt crypt32 ntdll synchronization").split()


def environment(tc, tools, mathlib, tmp):
    """Use explicit search paths. Never ask Elan, Lake or leanc for a tool."""
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC") if k in os.environ}
    system = Path(env["SystemRoot"]) / "System32"
    libs = []
    if mathlib:
        for project in [mathlib, *sorted((mathlib / ".lake/packages").iterdir())]:
            path = project / ".lake/build/lib/lean"
            if path.is_dir():
                require(path.resolve().is_relative_to(mathlib), "external package directory")
                libs.append(path)
        require(libs and (libs[0] / "Mathlib.olean").is_file(), "need a built Mathlib copy")
    libs.append(tc / "lib/lean")
    env.update(PATH=os.pathsep.join(map(str, [tools, system])), TEMP=str(tmp), TMP=str(tmp),
               TMPDIR=str(tmp), HOME=str(tmp), USERPROFILE=str(tmp), LEAN_SYSROOT=str(tc),
               LEAN_PATH=os.pathsep.join(map(str, libs)), LEAN_NUM_THREADS="2",
               ELAN_HOME=str(tmp / "no-elan"), LC_ALL="C")
    return env


def public_symbols(symbols):
    """Limit dynamic lookup to SDK initializers and ordinary, boxed declarations."""
    keep = set()
    for name in symbols:
        if name.startswith((b"initialize_", b"runtime_initialize_", b"meta_initialize_")):
            keep.add(name)
        elif name.startswith(b"l_"):
            unboxed = name.removesuffix(b"___boxed")
            # Auxiliary specializations are not interpreter entry points.
            if b"___" in unboxed.removeprefix(b"l___private"):
                continue
            boxed = unboxed + b"___boxed"
            keep.add(boxed if boxed in symbols else unboxed)
    return keep


def make_exports(nm, rows, file):
    # lld-link uses 16-bit export ordinals. Exporting every native specialization
    # or exporting both a function and its wrapper quickly exhausts this space.
    select = {r[3].encode() for r in rows if r[1] == "sdk" and
              r[0].partition(".")[0] in ("Init", "Std", "Lean")}
    found, symbols, active = set(), set(), False
    for line in nm.splitlines():
        if line.endswith(b":"):
            active = line[:-1] in select
            if active:
                found.add(line[:-1])
        elif active and re.fullmatch(rb"\w+", line):
            symbols.add(line)
    require(found == select and select, "incomplete llvm-nm member listing")
    exports = public_symbols(symbols)
    require(0 < len(exports) <= 65535, "PE symbol limit or unsupported llvm-nm output")
    file.write_bytes(b"EXPORTS\n" + b"\n".join(sorted(exports)) + b"\n")
    return len(exports)


def map_modules(path, rows, roots):
    """Check the transitive Lean imports against names actually retained by LLD."""
    by_init = {r[4].encode(): r[0] for r in rows}
    actual = set()
    pattern = re.compile(rb" (?:runtime_|meta_)?(initialize_\w+)\s*$")
    with path.open("rb") as f:
        for line in f:
            if b"initialize_" in line:
                m = pattern.search(line)
                if m and m[1] in by_init:
                    actual.add(by_init[m[1]])
    expected = dependencies(rows, roots)
    require(expected <= actual, "missing initializers " + str(sorted(expected - actual)[:6]))
    return expected, actual


def compile_driver(source, compiler, stock, tc, out, run, rows):
    name = source.stem
    require(source.suffix == ".lean" and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name),
            "use a plain Lean module filename")
    require(name not in {r[0] for r in rows}, "driver shadows an existing module")
    (out / source.name).write_bytes(source.read_bytes())
    c, asm, obj = name + ".c", name + ".s", name + ".o"
    run(compiler, *(["-j2"] if stock else []), "-c", c, source.name)
    text = (out / c).read_bytes()
    require(len(INIT.findall(text)) == 1 and MAIN.search(text), "expected a Lean program with main")
    modules = {r[4].encode(): r[0] for r in rows}
    imports = set(IMPORT.findall(text))
    require(imports and imports <= modules.keys(), "program imports unavailable modules")
    roots = sorted(modules[k] for k in imports)
    opts = ["--target=" + TRIPLE_WIN, *FLAGS, "-I", tc / "include", "-ffile-prefix-map=" + str(tc) + "=LeanSDK"]
    run("clang", *opts, "-S", "-masm=intel", c, "-o", asm)
    run("clang", "-cc1as", "-triple", TRIPLE_WIN, *AS_FLAGS, asm, "-o", obj)
    run("clang", *opts, "-c", c, "-o", "direct.obj")
    data = normalize((out / obj).read_bytes(), "windows")
    require(data == normalize((out / "direct.obj").read_bytes(), "windows"),
            "driver reassembly differs from direct compilation")
    (out / obj).write_bytes(data)
    (out / "direct.obj").unlink()
    listing = run("llvm-objdump", "-dr", "--x86-asm-syntax=intel", obj)
    (out / (name + ".disasm.txt")).write_bytes(listing)
    return obj, roots


def assemble_utf8(out, run):
    """Build the modern Windows RT_MANIFEST resource directly from assembly."""
    (out / "utf8.s").write_bytes((HERE / "utf8.s").read_bytes())
    run("clang", "-cc1as", "-triple", TRIPLE_WIN, *AS_FLAGS, "utf8.s", "-o", "utf8.o")
    obj = out / "utf8.o"
    data = normalize(obj.read_bytes(), "windows")
    require(b".rsrc" in data and b">UTF-8</activeCodePage>" in data, "missing UTF-8 resource")
    obj.write_bytes(data)
    return obj.name


def build(args):
    require(os.name == "nt", "use a Windows x64 host with Clang + MinGW-w64")
    folder = args.native.resolve(strict=True)
    tc, tools = (p.resolve(strict=True) for p in (args.toolchain, args.clang_dir))
    ml = args.mathlib.resolve(strict=True) if args.mathlib else None
    runtime_dir = args.runtime.resolve(strict=True) if args.runtime else None
    solver = args.solver.resolve(strict=True) if args.solver else None
    dest = args.out.resolve()
    require(not dest.exists(), "choose a new output directory")
    for path in (tc, tools.parent, ml, folder, runtime_dir, solver):
        require(not path or not dest.is_relative_to(path), "choose an output outside the inputs")
    meta, rows = verify(folder, "windows")
    lib = tc / "lib/lean"
    headers = tc / "include/lean"
    require({p.relative_to(headers).as_posix(): hash_path(p) for p in headers.rglob("*.h")}
            == meta["headers"], "the Lean headers do not match the assembly library")
    archive = folder / "libLeanAsm.a"
    if runtime_dir:
        import cpp_archive
        cpp_archive.verify(runtime_dir, meta["headers"])
        runtime = [runtime_dir / name for name in cpp_archive.LIBRARIES.values()]
    else:
        runtime = [lib / ("lib" + key + ".a") for key in ("leancpp", "leanrt")]
    if solver:
        import solver_archive
        solver_archive.verify(solver)
        runtime.append(solver / solver_archive.NAME)
    else:
        runtime.append(lib / "libcadical.a")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        tmp = Path(td)
        out = tmp / "program"
        out.mkdir()
        env = environment(tc, tools, ml, tmp)

        def run(tool, *argv):
            exe = tool if isinstance(tool, Path) else tools / (tool + ".exe")
            result = subprocess.run([exe, *argv], cwd=out, env=env, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, timeout=3600)
            if result.returncode:
                print(result.stdout.decode("utf-8", errors="replace")[:4000], file=sys.stderr)
                raise RuntimeError(f"{exe.name} exited with {result.returncode}")
            return result.stdout

        extra, exports = [], 0
        if args.shell:
            name = "lean"
            roots = ["Lean"]
            driver = runtime_dir / "lean.o"
            extra.append(runtime_dir / "shell.o")
        elif args.program:
            name = args.program
            driver = folder / "programs" / (name + ".o")
            require(driver.is_file() and driver.relative_to(folder).as_posix() in meta["programs"],
                    "selected program is absent")
            roots = [name]
        else:
            source = (HERE / "AsmFrontend.lean" if args.frontend else args.source).resolve(strict=True)
            compiler = args.compiler.resolve(strict=True) if args.compiler else tc / "bin/lean.exe"
            name = "asm-lean" if args.frontend else source.stem
            driver, roots = compile_driver(source, compiler, not args.compiler, tc, out, run, rows)
        if args.support_asm:
            support = args.support_asm.resolve(strict=True)
            require(support.suffix == ".s" and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", support.stem)
                    and support.stem.lower() != name.lower(), "choose a separate support .s file")
            (out / support.name).write_bytes(support.read_bytes())
            obj = support.stem + ".o"
            run("clang", "-cc1as", "-triple", TRIPLE_WIN, *AS_FLAGS, support.name, "-o", obj)
            (out / obj).write_bytes(normalize((out / obj).read_bytes(), "windows"))
            listing = run("llvm-objdump", "-dr", "--x86-asm-syntax=intel", obj)
            (out / (support.stem + ".disasm.txt")).write_bytes(listing)
            extra.append(obj)
        if args.utf8:
            require(name.lower() != "utf8" and not (out / "utf8.s").exists(), "reserved name utf8")
            extra.append(assemble_utf8(out, run))
        if args.frontend or args.shell:
            symbols = run("llvm-nm", "--defined-only", "-g", "--just-symbol-name", archive)
            exports = make_exports(symbols, rows, out / "frontend.def")
            extra.append("frontend.def")
        exe = name + ".exe"
        # No Lean-generated SDK archive and no Lean import library appears here.
        run("clang++", "--target=" + TRIPLE_WIN, "-fuse-ld=lld", "-static", "-o", exe,
            "-Wl,--stack,104857600", "-Wl,--gc-sections", "-Wl,--no-insert-timestamp",
            "-Wl,-Map,program.map", driver, archive, *runtime, *("-l" + s for s in LIBS), *extra)
        wanted, linked = map_modules(out / "program.map", rows, roots)
        (out / "program.map").unlink()
        report = run("llvm-readobj", "--coff-imports", exe)
        (out / "IMPORTS.txt").write_bytes(report)
        dlls = sorted({x.decode().lower() for x in re.findall(rb"Name: (\S+\.dll)", report, re.I)})
        require(dlls and all("lean" not in d for d in dlls), "unexpected Lean DLL dependency")
        if args.utf8:
            require(b">UTF-8</activeCodePage>" in (out / exe).read_bytes(), "missing manifest")
        modules = ["module\tin_import_graph\n"]
        modules.extend(f"{key}\t{int(key in wanted)}\n" for key in sorted(linked))
        (out / "LINKED.tsv").write_bytes("".join(modules).encode())
        summary = dict(schema=1, platform="windows", target=TRIPLE_WIN, executable=exe, imports=dlls,
                       archive_sha256=meta["archive_sha256"], roots=roots,
                       runtime={p.name: hash_path(p) for p in runtime}, exports_requested=exports,
                       required=len(wanted), linked=len(linked),
                       mathlib=sum(k == "Mathlib" or k.startswith("Mathlib.") for k in linked),
                       files={p.name: hash_path(p) for p in out.iterdir() if p.is_file()})
        if runtime_dir:
            summary["cpp_build_sha256"] = hash_path(runtime_dir / "RUNTIME.json")
        if solver:
            summary["solver_build_sha256"] = hash_path(solver / "SOLVER.json")
        (out / "LINK.json").write_bytes(canonical(summary))
        out.rename(dest)
        print(f"{exe}: {len(linked)} linked modules, {summary['mathlib']} Mathlib, "
              f"{len(wanted)} required, {exports} requested exports")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", type=Path, required=True, help="Windows native_archive output")
    parser.add_argument("--toolchain", type=Path, required=True, help="matching copied Lean SDK")
    parser.add_argument("--clang-dir", type=Path, required=True, help="Clang/MinGW bin with LLVM tools")
    parser.add_argument("--mathlib", type=Path, help="physical copy of a built Mathlib project")
    parser.add_argument("--out", type=Path, required=True, help="new program directory")
    parser.add_argument("--compiler", type=Path, help="trusted asm-lean.exe for compiling the driver")
    parser.add_argument("--runtime", type=Path, help="C++ assembly output from cpp_archive.py")
    parser.add_argument("--support-asm", type=Path, help="trusted Win64 .s file for --source")
    parser.add_argument("--solver", type=Path, help="CaDiCaL output from solver_archive.py")
    parser.add_argument("--utf8", action="store_true", help="embed UTF-8 manifest for modern Windows")
    program = parser.add_mutually_exclusive_group(required=True)
    program.add_argument("--frontend", action="store_true", help="build asm-lean.exe")
    program.add_argument("--shell", action="store_true", help="link upstream CLI using --runtime")
    program.add_argument("--source", type=Path, help="trusted .lean source with main")
    program.add_argument("--program", choices=sorted(PROGRAMS), help="link an existing program object")
    args = parser.parse_args()
    if args.support_asm and not args.source:
        parser.error("--support-asm requires --source")
    if (args.program or args.shell) and args.compiler:
        parser.error("--program and --shell do not compile source")
    if args.solver and not args.runtime:
        parser.error("--solver requires --runtime")
    if args.shell and not args.runtime:
        parser.error("--shell requires --runtime")
    build(args)


if __name__ == "__main__":
    main()
