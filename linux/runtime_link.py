#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Link an x86-64 musl executable from checked Linux assembly products."""
import argparse
import json
from pathlib import Path
import re
import shutil
import tempfile
import zipfile

from runtime_export import (HERE, LIBS, PLATFORM, TARGET, canonical, cpp, digest, hash_path, record,
                            require, run, verify_inputs)
from assembly_export import FLAGS, normalize
from link_assembly import map_modules
from native_archive import PROGRAMS
from verify_native import verify

SUITE = {"shell": "lean", "lake": "LakeMain", "ir": "LeanIR", "checker": "LeanChecker",
         "export": "LeanExport", "leanc": "Leanc", "everything": "Everything"}
INTERP = "/lib/ld-musl-x86_64.so.1"
DSOS = {
    "libstdc++.so.6": "libstdc++.so.6.0.33", "libgcc_s.so.1": "libgcc_s.so.1",
    "libgmp.so.10": "libgmp.so.10.5.0", "libuv.so.1": "libuv.so.1.0.0",
    "libssl.so.3": "libssl.so.3", "libcrypto.so.3": "libcrypto.so.3",
    "libicui18n.so.76": "libicui18n.so.76.1", "libicuuc.so.76": "libicuuc.so.76.1",
    "libicudata.so.76": "libicudata.so.76.1", "libz.so.1": "libz.so.1.4",
}
LIBC = "libc.musl-x86_64.so.1"
RUNTIME_INPUTS = {*LIBS.values(), *cpp.SHELL.values(), "platform.o"}


def check_runtime(runtime, inputs, meta):
    spec = json.loads((runtime / "RUNTIME.json").read_bytes())
    config = spec["config"]
    require(config["schema"] == 1 and config["target"] == TARGET and
            config["revision"] == cpp.REVISION and config["headers"] == meta["headers"] and
            config["input_manifest"] == digest(canonical(inputs)), "runtime inputs do not match")
    require(set(spec["files"]) == RUNTIME_INPUTS, "unexpected link input")
    for name, checksum in spec["files"].items():
        require(hash_path(runtime / name) == checksum, "changed runtime file " + name)
    units = spec["units"]
    require(len(units) == 170 and {item["id"] for item in units.values()} ==
            {f"u{i:03}" for i in range(170)}, "incomplete runtime")
    for key, unit in units.items():
        require(unit["input"]["name"] == key and unit["direct"] == unit["files"]["code.o"],
                "invalid direct comparison " + key)
    for src, name in {**{"lean/" + k: v for k, v in cpp.SHELL.items()}, PLATFORM: "platform.o"}.items():
        require(units[src]["direct"] == spec["files"][name], "wrong driver " + name)
    return spec


def needed(report):
    names = sorted(k.decode() for k in re.findall(rb"\(NEEDED\).*?\[(.*?)\]", report))
    require(LIBC in names and set(names) <= set(DSOS) | {LIBC} and len(names) == len(set(names)),
            "unexpected shared libraries " + str(names))
    require(b"(TEXTREL)" not in report and b"(RPATH)" not in report and b"(RUNPATH)" not in report,
            "unexpected dynamic tags")
    return names


EVERYTHING_C = "e6b8ca6e5b9139333ef4eb421c4ec1998790b27b2f8f930ae1fe59041ecd8b98"


def compile_example(args, out, meta):
    """Build tests/export/Everything.lean's pinned C output, not a prebuilt object."""
    source = args.driver_c.resolve(strict=True)
    tc = args.toolchain.resolve(strict=True)
    include = tc / "include"
    require({p.relative_to(include / "lean").as_posix(): hash_path(p)
             for p in (include / "lean").rglob("*.h")} == meta["headers"],
            "wrong Lean C headers")
    text = source.read_bytes()
    require(digest(text) == EVERYTHING_C, "unexpected C for Everything.lean")
    (out / "Everything.c").write_bytes(text)
    (out / "Everything.lean").write_bytes((HERE.parent / "tests/export/Everything.lean").read_bytes())

    def invoke(tool, *argv):
        return run(args.clang_dir.resolve(strict=True), out, tool, argv, args.reserve_mib)

    opts = ["--target=" + TARGET, *FLAGS, "-ffreestanding", "-fPIC", "-I", include,
            "-ffile-prefix-map=" + str(tc) + "=LeanSDK"]
    invoke("clang", *opts, "-S", "-masm=intel", "Everything.c", "-o", "Everything.s")
    invoke("clang", "-cc1as", "-triple", TARGET, *cpp.AS_FLAGS, "Everything.s", "-o", "Everything.o")
    invoke("clang", *opts, "-c", "Everything.c", "-o", "direct.o")
    actual = normalize((out / "Everything.o").read_bytes(), "linux")
    require(actual == normalize((out / "direct.o").read_bytes(), "linux"), "driver reassembly mismatch")
    dump = invoke("llvm-objdump", "-dr", "--x86-asm-syntax=intel", "Everything.o")
    require(b"initialize_Everything" in dump and b"initialize_mathlib_Mathlib" in dump, "wrong imports")
    (out / "Everything.disasm.txt").write_bytes(dump)
    return digest(actual)


def example_mode(program, c, tc, bundle):
    require(bool(c) == bool(tc), "supply both --driver-c and --toolchain")
    require(int(bool(c)) + int(bool(bundle)) == int(program == "Everything"),
            "Everything needs either C with headers or --example-zip")


def reassemble_example(args, out, meta, spec):
    """Regenerate the example from Runtime.zip without a C compiler frontend."""
    from runtime_bundle import inspect_bundle
    path = args.example_zip.resolve(strict=True)
    runtime, reference, sources_only = inspect_bundle(path)
    require(runtime == spec and reference["archive_sha256"] == meta["archive_sha256"],
            "example needs matching runtime and native libraries")
    with zipfile.ZipFile(path) as z:
        for suffix in (("s",) if sources_only else ("lean", "c", "s")):
            name = "Everything." + suffix
            data = z.read("example/" + name)
            require(digest(data) == reference["files"][name], "changed example " + name)
            (out / name).write_bytes(data)
    tools = args.clang_dir.resolve(strict=True)
    run(tools, out, "clang", ["-cc1as", "-triple", TARGET, *cpp.AS_FLAGS,
                              "Everything.s", "-o", "Everything.o"], args.reserve_mib)
    require(hash_path(out / "Everything.o") == reference["direct_sha256"],
            "reassembled example differs from direct object")
    dump = run(tools, out, "llvm-objdump", ["-dr", "--x86-asm-syntax=intel",
               "Everything.o"], args.reserve_mib)
    require(digest(dump) == reference["files"]["Everything.disasm.txt"], "listing differs")
    (out / "Everything.disasm.txt").write_bytes(dump)
    return reference


def suite_args(args):
    """Only the native Mathlib example has a separate compiler or assembly input."""
    example_mode("Everything", args.driver_c, args.toolchain, args.example_zip)
    for folder, name in SUITE.items():
        child = argparse.Namespace(**vars(args))
        child.program, child.out = name, args.out / folder
        if name != "Everything":
            child.driver_c = child.toolchain = child.example_zip = None
        yield child


def link(args):
    require(0 <= args.reserve_mib <= 1048576, "invalid reserve")
    native, runtime, root, tools = (p.resolve(strict=True) for p in
                                    (args.native, args.runtime, args.inputs, args.clang_dir))
    dest = args.out.resolve()
    require(not dest.exists() and not any(dest.is_relative_to(p)
            for p in (native, runtime, root, tools.parent)), "choose a new separate output")
    inputs = verify_inputs(root)
    meta, rows = verify(native, "linux")
    spec = check_runtime(runtime, inputs, meta)
    shell = args.program == "lean"
    example = args.program == "Everything"
    example_mode(args.program, args.driver_c, args.toolchain, args.example_zip)
    name = "lake" if args.program == "LakeMain" else args.program.lower()
    if example:
        driver = ["payload/Everything.o"]
    elif shell:
        driver = [runtime / "lean.o", runtime / "shell.o"]
    else:
        rel = "programs/" + args.program + ".o"
        require(rel in meta["programs"], "missing program")
        driver = [native / rel]
    roots = ["Mathlib" if example else "Lean" if shell else args.program]
    sysroot = root / "sysroot"
    lib = sysroot / "usr/lib"
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        tmp = Path(td)
        out = tmp / "payload"
        out.mkdir()

        def invoke(program, *argv):
            return run(tools, tmp, program, argv, args.reserve_mib)

        reference = None
        if args.example_zip:
            reference = reassemble_example(args, out, meta, spec)
            direct = reference["direct_sha256"]
        elif example:
            direct = compile_example(args, out, meta)
        shutil.copyfile(HERE / "dso-handle.s", tmp / "dso-handle.s")
        invoke("clang", "-cc1as", "-triple", TARGET, *cpp.AS_FLAGS,
               "dso-handle.s", "-o", "dso-handle.o")
        # Resolve the platform object before the archive. No original Lean
        # distribution or external compiler search path is passed to lld.
        invoke("ld.lld", "-m", "elf_x86_64", "-pie", "--gc-sections", "--eh-frame-hdr",
               *([] if example else ["--export-dynamic"]), "--threads=2", "-z", "now", "-z", "relro", "-z", "noexecstack",
               "--dynamic-linker=" + INTERP, "-Map=program.map", "-o", name, lib / "Scrt1.o",
               lib / "crti.o", "dso-handle.o", *driver, runtime / "platform.o",
               "--start-group", native / "libLeanAsm.a", *(runtime / l for l in LIBS.values()),
               "--end-group", "--as-needed", *(lib / d for d in DSOS.values()),
               sysroot / INTERP.lstrip("/"), lib / "crtn.o")
        wanted, linked = map_modules(tmp / "program.map", rows, roots)
        report = invoke("llvm-readelf", "-h", "-l", "-d", "-W", name)
        require(b"ELF64" in report and b"DYN" in report and b"X86-64" in report.upper() and
                INTERP.encode() in report, "expected a musl x86-64 executable")
        dsos = needed(report)
        (out / "ELF.txt").write_bytes(report)
        (out / "LINKED.tsv").write_bytes(("module\tin_import_graph\n" + "".join(
            f"{k}\t{int(k in wanted)}\n" for k in sorted(linked))).encode())
        (tmp / name).rename(out / name)
        (out / name).chmod(0o755)
        summary = dict(schema=1, platform="linux", target=TARGET, executable=name, imports=dsos,
                       archive_sha256=meta["archive_sha256"], archive_target=meta["target"], roots=roots,
                       runtime=spec["files"], runtime_sha256=hash_path(runtime / "RUNTIME.json"),
                       dso_handle_sha256=hash_path(tmp / "dso-handle.o"), required=len(wanted),
                       linked=len(linked), files={p.name: hash_path(p) for p in out.iterdir()})
        if example:
            summary["direct_sha256"] = direct
        if reference:
            for key in ("executable", "target", "archive_sha256", "runtime_sha256", "dso_handle_sha256",
                        "required", "linked", "imports", "roots"):
                require(summary[key] == reference[key], "different link result: " + key)
            require(all(reference["files"][k] == v for k, v in summary["files"].items()),
                    "relinked executable or report differs")
        record(out / "LINK.json", summary)
        out.rename(dest)
        print(name, "required", len(wanted), "linked", len(linked), "imports", dsos,
              summary["files"][name], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("inputs", "runtime", "native", "clang-dir", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--program", default="lean", choices=["all", "lean", "Everything", *sorted(PROGRAMS)])
    parser.add_argument("--driver-c", type=Path, help="Everything.c from the pinned Lean compiler")
    parser.add_argument("--toolchain", type=Path, help="copied SDK headers for Everything")
    parser.add_argument("--example-zip", type=Path, help="assemble the example directly from Runtime.zip")
    parser.add_argument("--reserve-mib", type=int, default=8192)
    args = parser.parse_args()
    if args.program == "all":
        require(not args.out.exists(), "choose a new suite directory")
        for target in suite_args(args):
            link(target)
    else:
        link(args)
