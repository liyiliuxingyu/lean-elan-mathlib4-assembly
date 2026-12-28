#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the relocatable LeanAsmBuild driver and its offline Windows add-on."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile

from link_assembly import HERE, AS_FLAGS, FLAGS, TRIPLE_WIN, LIBS, canonical, hash_path, require
from link_assembly import assemble_utf8
from cpp_archive import LIBRARIES
from audit import inspect

NAME = "Lean-Builder"
SDK = "Lean-4.39"
BIN = ("clang.exe clang++.exe ld.lld.exe llvm-objdump.exe libc++.dll libclang-cpp.dll "
       "libLLVM-23.dll libffi-8.dll libiconv-2.dll libxml2-16.dll libz-1.dll libzstd.dll "
       "zlib1.dll").split()
CRT = "c++ mingw32 unwind moldname mingwex msvcrt kernel32".split()
LICENSES = ("clang clang-libs lld llvm-libs llvm-tools libffi libiconv libxml2 zlib zstd "
            "libc++-runtime libc++ libunwind compiler-rt crt headers").split()
MANIFEST = "BUILDER.json"


def options(utf8=False):
    # Substituted paths are always double-quoted. No user-provided switch is
    # interpreted by Clang. The executable directory is denoted by @.
    common = ["--target=" + TRIPLE_WIN, *FLAGS, r'-I"@\include"', '"-ffile-prefix-map=@=LeanSDK"']
    return {
        "c_flags": [*common, "-S", "-masm=intel", "Program.c", "-o", "Program.s"],
        "direct_flags": [*common, "-c", "Program.c", "-o", "Direct.obj"],
        "asm_flags": ["-cc1as", "-triple", TRIPLE_WIN, *AS_FLAGS, "Program.s", "-o", "Program.o"],
        "link_flags": ["--target=" + TRIPLE_WIN, "-fuse-ld=lld", "-static", "-o", "Program.exe",
                       "-Wl,--stack,104857600", "-Wl,--gc-sections", "-Wl,--no-insert-timestamp",
                       "Program.o", *([r'"@\lib\utf8.o"'] if utf8 else []), r'-L"@\lib"',
                       "-lLeanAsm", "-lLeanCoreAsm", "-lLeanRuntimeAsm",
                       "-lcadical", *("-l" + s for s in LIBS)],
    }


def build_driver(dst, utf8=False):
    args = ['.section .rdata,"dr"']
    for key, flags in options(utf8).items():
        value = " ".join(flags)
        require(len(value) < 3000 and value.count("@") <= 4, "command too long")
        args.append(key + ": .asciz " + json.dumps(value))
    names = dict(input_lean="Program.lean", input_s="Program.s", input_o="Program.o",
                 input_c="Program.c", direct_o="Direct.obj", listing="Program.disasm.txt")
    for label, name in names.items():
        args.append(label + ": .short " + ",".join(str(ord(c)) for c in name) + ",0")
    with tempfile.TemporaryDirectory(dir=dst) as work:
        tmp = Path(work)
        (tmp / "build-args.inc").write_bytes(("\n".join(args) + "\n").encode("ascii"))
        subprocess.run(["as", "--64", "-I", HERE, "-I", HERE.parent, HERE / "builder.s", "-o", "builder.o"], cwd=tmp, check=True)
        subprocess.run(["ld", "-m", "i386pep", "--subsystem", "console:6.2", "--major-os-version",
                        "6", "--minor-os-version", "2", "--no-insert-timestamp", "--dynamicbase",
                        "--nxcompat", "--high-entropy-va", "-s", "-e", "win_start", "builder.o",
                        "-lkernel32", "-lshell32", "-o", "LeanAsmBuild.exe"], cwd=tmp, check=True)
        # Some MinGW linkers cannot open an absolute Unicode output path.
        with (dst / "LeanAsmBuild.exe").open("xb") as output:
            output.write((tmp / "LeanAsmBuild.exe").read_bytes())
        smoke = subprocess.check_output([dst / "LeanAsmBuild.exe", "--help"], cwd=tmp, timeout=30)
        require(b"LeanAsmBuild / Windows x64" in smoke, "driver failed to start")


def build_studio(dst, *, test=False):
    """Link the Win64 dialog. Test-only switches never enter a shipped binary."""
    name = "LeanAsmStudio.exe"
    with tempfile.TemporaryDirectory(dir=dst) as work:
        tmp = Path(work)
        # Some MinGW tools cannot open absolute Unicode output paths.
        for name_in in ("studio.rc", "application.manifest"):
            shutil.copyfile(HERE/name_in, tmp/name_in)
        subprocess.run(["windres", "--codepage=65001", "--target=pe-x86-64", "-i", "studio.rc",
                        "-O", "coff", "-o", "dialog.o"], cwd=tmp, check=True)
        flags = ["--defsym", "STUDIO_TEST=1"] if test else []
        subprocess.run(["as", "--64", "-I", HERE, *flags, HERE/"studio.s", "-o", "studio.o"],
                       cwd=tmp, check=True)
        subprocess.run(["ld", "-m", "i386pep", "--subsystem", "windows:6.2", "--major-os-version",
                        "6", "--minor-os-version", "2", "--no-insert-timestamp", "--dynamicbase",
                        "--nxcompat", "--high-entropy-va", "-s", "-e", "win_start", "studio.o",
                        "dialog.o", "-lkernel32", "-luser32", "-lgdi32", "-lshell32", "-lcomdlg32",
                        "-o", name], cwd=tmp, check=True)
        with (dst/name).open("xb") as output:
            output.write((tmp/name).read_bytes())


def headers(llvm, tc, dst):
    """Include the headers used by both library modules and the Windows main shim."""
    with tempfile.TemporaryDirectory(dir=dst) as folder:
        tmp = Path(folder)
        src = tmp / "Probe.c"
        src.write_bytes(b"#include <lean/lean.h>\n#include <windows.h>\n")
        env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC") if k in os.environ}
        env.update(PATH=str(llvm / "bin") + os.pathsep + str(Path(env["SystemRoot"]) / "System32"),
                   TMP=str(tmp), TEMP=str(tmp), HOME=str(tmp))
        cc = llvm / "bin/clang.exe"
        version = subprocess.check_output([cc, "--version"], env=env, cwd=tmp).splitlines()[0]
        require(version.startswith(b"clang version 23.1.7 "), "need the pinned Clang distribution")
        query = subprocess.check_output([cc, "--target=" + TRIPLE_WIN, *FLAGS, "-M", "-MT", "M", "-I",
                                         tc / "include", "Probe.c"], env=env, cwd=tmp)
        text = query.replace(b"\r", b"").replace(b"\\\n", b" ").decode()
        require(text.startswith("M: "), "unexpected dependency file")
        found = set()
        for token in re.findall(r"(?:\\ |[^\s])+", text[3:]):
            path = (tmp / token.replace("\\ ", " ").replace("$$", "$")).resolve(strict=True)
            if path == src or path.is_relative_to(tc / "include/lean"):
                continue
            require(path.is_relative_to(llvm / "include") or
                    path.is_relative_to(llvm / "lib/clang/23/include"), "unexpected header " + str(path))
            found.add(path)
        require(found, "no Clang headers found")
        return version.decode(), sorted(found)


def assemble(args, dst):
    tc, llvm, native, rt, kit = (p.resolve(strict=True) for p in
                                (args.toolchain, args.llvm, args.native, args.runtime, args.kit))
    offline = json.loads((kit / "OFFLINE.json").read_bytes())
    for path, tag in ((native / "NATIVE.json", "NATIVE.json"), (rt / "RUNTIME.json", "RUNTIME.json")):
        require(hash_path(path) == offline["files"]["reports/" + tag], "different " + tag)
    require(hash_path(kit / "bin/lean.exe") == offline["files"]["bin/lean.exe"], "modified compiler")
    archive = json.loads((native / "NATIVE.json").read_bytes())
    runtime = json.loads((rt / "RUNTIME.json").read_bytes())
    history = json.loads((kit / "reports/shell.json").read_bytes())
    require(archive["platform"] == "windows" and runtime["headers"] == archive["headers"],
            "incompatible archives")

    def copy(src, name, expected=None):
        output = dst / name
        require(output.resolve().is_relative_to(dst) and not output.exists(), "bad output " + name)
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, output)
        require(hash_path(output) == (expected or hash_path(src)), "copied bytes differ: " + name)

    def tree(folder, prefix):
        require(folder.is_dir(), "missing license folder " + str(folder))
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                require(path.resolve().is_relative_to(folder), "unexpected external license")
                copy(path, prefix + "/" + path.relative_to(folder).as_posix())

    utf8 = "utf8.o" in history["files"]
    if utf8:
        lib = dst / "lib"
        lib.mkdir()

        if args.support:
            copy(rt / "utf8.o", "lib/utf8.o", history["files"]["utf8.o"])
        else:
            def run(tool, *argv):
                subprocess.run([llvm / "bin" / (tool + ".exe"), *argv], cwd=lib,
                               check=True, stdin=subprocess.DEVNULL, timeout=60)

            assemble_utf8(lib, run)
        require(hash_path(lib / "utf8.o") == history["files"]["utf8.o"],
                "manifest object differs from the compiler")
    build_driver(dst, utf8)
    build_studio(dst)
    version, extra = headers(llvm, tc, dst)
    print("Driver built,", len(extra), "required Clang/CRT headers", flush=True)
    for name, expected in archive["headers"].items():
        copy(tc / "include/lean" / name, "include/lean/" + name, expected)
    for path in extra:
        copy(path, "llvm/" + path.relative_to(llvm).as_posix())
    for name in BIN:
        copy(llvm / "bin" / name, "llvm/bin/" + name)
    objects = ["crtbegin.o", "crtend.o", "crt2.o", "clang/23/lib/windows/libclang_rt.builtins-x86_64.a"]
    for name in objects + sorted({"lib" + n + ".a" for n in CRT + LIBS}):
        copy(llvm / "lib" / name, "llvm/lib/" + name)
    solver_hash = offline["files"].get("reports/SOLVER.json")
    require(solver_hash == history.get("solver_build_sha256") and bool(solver_hash) == bool(args.solver),
            "use the same --solver setting as the offline kit")
    if args.solver:
        solver = args.solver.resolve(strict=True)
        if args.support:
            # The fixed-layout build has no original solver source ZIP.
            # Audit the three archive indexes, drivers and notices together.
            from assembly_suite import verify_support
            verify_support(rt)
        else:
            import solver_archive
            solver_archive.verify(solver)
        require(hash_path(solver / "SOLVER.json") == solver_hash, "different CaDiCaL build")
        copy(solver / "SOLVER.json", "lib/SOLVER.json", solver_hash)
        library = solver / "libcadical.a"
    else:
        library = tc / "lib/lean/libcadical.a"
    copy(library, "lib/libcadical.a", history["runtime"]["libcadical.a"])
    for name in LIBRARIES.values():
        copy(rt / name, "lib/" + name, runtime["files"][name])
    copy(native / "libLeanAsm.a", "lib/libLeanAsm.a", archive["archive_sha256"])
    tree(kit / "LICENSES", "LICENSES")
    for key in LICENSES:
        if not (dst / "LICENSES/clang64" / key).exists():
            tree(llvm / "share/licenses" / key, "LICENSES/clang64/" + key)
    copy(HERE.parent / "tests/export/Solver.lean", "examples/Solver.lean",
         offline["files"].get("examples/Solver.lean"))
    # Build a reference even when pairing with a kit predating this fixture.
    (dst / "examples/Solver.expected").write_bytes(b"UNSAT SAT SAT UNSAT\n")
    for sample in ("Probe", "Rejected", "Identity", "Everything"):
        name = "examples/" + sample + ".lean"
        copy(kit / name, name, offline["files"][name])
    checker = args.checker.resolve(strict=True)
    require(inspect(checker.read_bytes())[0] == "console", "expected a console proof checker")
    copy(checker, "lean-v5-check.exe")
    # Use the same as-built converter pair as the portable Windows package.
    for name in ("lean-object.exe", "lean-assemble.exe"):
        tool = checker.with_name(name)
        require(inspect(tool.read_bytes())[0] == "console", "expected console " + name)
        if name == "lean-object.exe":
            require(b"--listing INPUT.o" in tool.read_bytes(), "build the matching native listing reader first")
        copy(tool, name)
    for src, name in (("Builder-Guide.txt", "README.txt"), ("Builder-Test.cmd", "Builder-Test.cmd"),
                      ("Build-File.cmd", "Build-File.cmd"), ("Recover-Object.cmd", "Recover-Object.cmd")):
        data = (HERE / src).read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        (dst / name).write_bytes(data)
    files = {p.relative_to(dst).as_posix(): hash_path(p) for p in sorted(dst.rglob("*")) if p.is_file()}
    info = dict(schema=1, target=TRIPLE_WIN, clang=version, compiler=offline["files"]["bin/lean.exe"],
                sdk=SDK, recovery=1, via_object=1, native_listing=1, studio=1,
                flags=options(utf8), files=files)
    (dst / MANIFEST).write_bytes(canonical(info))
    print("Prepared", len(files), "files", flush=True)


def validate(info):
    files = info["files"]
    require(info["schema"] == 1 and info["sdk"] == SDK and info["target"] == TRIPLE_WIN and
            info["flags"] == options("lib/utf8.o" in files) and len(files) == len({name.casefold() for name in files}),
            "wrong builder format")
    require({"lib/libLeanAsm.a", "LeanAsmBuild.exe", "lean-v5-check.exe", "Builder-Test.cmd",
             "Build-File.cmd",
             *("llvm/bin/" + name for name in BIN)} <= files.keys(), "incomplete builder")
    if "recovery" in info:
        require(info["recovery"] == 1 and "Recover-Object.cmd" in files, "missing COFF recovery command")
    if "via_object" in info:
        require(info["via_object"] == 1 and {"lean-object.exe", "lean-assemble.exe"} <= files.keys(),
                "missing native COFF converters")
    if "native_listing" in info:
        require(info["native_listing"] == info.get("via_object") == 1, "missing native reader for listing")
    if "studio" in info or "LeanAsmStudio.exe" in files:
        require(info.get("studio") == info.get("via_object") == 1 and
                {"LeanAsmStudio.exe", "examples/Probe.lean", "examples/Identity.lean"} <= files.keys(),
                "incomplete offline dialog")
    if "lib/SOLVER.json" in files:
        require({"examples/Solver.lean", "lib/libcadical.a"} <= files.keys(), "incomplete solver files")
    for name in files:
        require(not name.startswith("/") and ":" not in name and "\\" not in name and
                not set(name.split("/")) & {"", ".", ".."}, "invalid member name")


def verify(folder):
    info = json.loads((folder / MANIFEST).read_bytes())
    validate(info)
    for name, digest in info["files"].items():
        path = (folder / name).resolve(strict=True)
        require(path.is_relative_to(folder) and hash_path(path) == digest, "changed file " + name)
    require(hash_path(folder.parent / SDK / "bin/lean.exe") == info["compiler"],
            "need the matching sibling " + SDK)
    if "lib/SOLVER.json" in info["files"]:
        manifest = json.loads((folder / "lib/SOLVER.json").read_bytes())
        require(manifest["files"]["libcadical.a"] == info["files"]["lib/libcadical.a"] and
                hash_path(folder.parent / SDK / "reports/SOLVER.json") == info["files"]["lib/SOLVER.json"],
                "solver and sibling compiler do not agree")
    print("Verified builder and sibling compiler", flush=True)
    return info


def pack(folder, target):
    info = verify(folder)
    with zipfile.ZipFile(target, "x", zipfile.ZIP_DEFLATED, compresslevel=3) as z:
        for name in [*info["files"], MANIFEST]:
            z.write(folder / name, NAME + "/" + name)
    with zipfile.ZipFile(target) as z:
        require(len(z.infolist()) == len(info["files"]) + 1 and
                json.loads(z.read(NAME + "/" + MANIFEST)) == info, "invalid ZIP inventory")
        for name, expected in info["files"].items():
            h = hashlib.sha256()
            with z.open(NAME + "/" + name) as f:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    h.update(chunk)
            require(h.hexdigest() == expected, "bad archived file " + name)
    print("Verified ZIP", target.stat().st_size, hash_path(target), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    action = p.add_mutually_exclusive_group(required=True)
    action.add_argument("--out", type=Path, help="new builder directory next to the unpacked offline kit")
    action.add_argument("--verify", type=Path)
    action.add_argument("--pack", type=Path)
    for option in ("archive", "toolchain", "llvm", "native", "runtime", "kit", "checker", "solver"):
        p.add_argument("--" + option, type=Path)
    p.add_argument("--support", type=Path,
                   help="use verified runtime libraries, solver and utf8.o from lean-pack --images")
    a = p.parse_args()
    if a.support:
        if not a.out or a.runtime or a.solver:
            p.error("--support requires --out and replaces --runtime and --solver")
        a.runtime = a.solver = a.support
    require(os.name == "nt", "Windows x64 required")
    if a.verify:
        verify(a.verify.resolve(strict=True))
    elif a.pack:
        require(a.archive, "specify --archive")
        pack(a.pack.resolve(strict=True), a.archive)
    else:
        inputs = (a.toolchain, a.llvm, a.native, a.runtime, a.kit, a.checker)
        require(all(inputs), "provide --toolchain --llvm --native --runtime --kit --checker")
        if a.solver:
            inputs += (a.solver,)
        out = a.out.resolve()
        require(not out.exists() and all(not out.is_relative_to(i.resolve()) for i in inputs),
                "choose a new output folder outside input trees")
        require((out.parent / SDK).samefile(a.kit), "place next to " + SDK)
        with tempfile.TemporaryDirectory(dir=out.parent) as d:
            staging = Path(d) / NAME
            staging.mkdir()
            assemble(a, staging)
            staging.rename(out)
        verify(out)


if __name__ == "__main__":
    main()
