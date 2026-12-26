#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Rebuild Elan for modern Windows x64 using trusted assembly and a GNU toolchain."""
import argparse
from pathlib import Path
import re
import shutil
import tempfile
import zipfile

import elan_emit as emit
import elan_imports as imp
from elan_bundle import SUMMARY, inspect, runner
from elan_c import native_coff
from elan_native import AS_FLAGS, TARGET, response
from assembly_only import ordered
from preassemble import LLVM
from rebuild_sdk import digest, hash_path, require, stable, wait_memory

# ld sorts import descriptors by path. Relative names sorting ahead of the
# absolute MinGW libraries make the order independent of the workspace drive.
DLL = "00-imports/" + imp.IMPORT
BEFORE = ["-fno-use-linker-plugin", "-Wl,--dynamicbase", "-Wl,--disable-auto-image-base",
          "-m64", "-Wl,--high-entropy-va", "symbols.o", "elan_init.o", "rust_allocator.o",
          "-Wl,-Bstatic"]
AFTER = ["-Wl,-Bdynamic", DLL, "-lws2_32", "-lcrypt32", DLL, "-lbcrypt", "-ladvapi32", DLL,
         "-lkernel32", "-lkernel32", "-lntdll", "-luserenv", "-lws2_32", "-ldbghelp",
         "-lsynchronization", "-lgcc_eh", "-l:libpthread.a", "-lmsvcrt", "-lmingwex",
         "-lmingw32", "-lgcc", "-lmsvcrt", "-lmingwex", "-luser32", "-lkernel32",
         "-Wl,--nxcompat", "-o", "elan.exe", "-Wl,--gc-sections", "-Wl,-O1", "-nodefaultlibs",
         "-Wl,--no-insert-timestamp", "-Wl,-Map,link.map"]


def object_tasks(meta):
    for key, item in meta["project"].items():
        yield ("src/" + key + ".s", item["object"], item["flags"] if item["kind"] == "native" else None)
    for row in meta["std"]["units"]:
        yield (row["source"], row["object"], None)
    for key in ("symbols", "aliases"):
        yield ("support/" + key + ".s", None, None)


def assemble(z, meta, root, ctx):
    llvm, gcc, call, jobs, cache = ctx
    tasks = list(object_tasks(meta))

    def work(task):
        source, expected, flags = task
        folder = root / source[:-2]
        folder.mkdir(parents=True)
        code = z.read(source)
        require(digest(code) == meta["files"][source], "changed assembly " + source)
        path = folder / "module.o"
        (folder / "module.s").write_bytes(code)
        item = cache / (expected + ".o") if cache and expected else None
        if item and item.is_file():
            require(item.resolve().is_relative_to(cache), "external cache path")
            data = item.read_bytes()
            require(digest(data) == expected and native_coff(data) == data, "corrupt object cache")
            path.write_bytes(data)
            return source, path, True
        if flags is not None:
            call(folder, gcc / "gcc.exe", "-m64", *flags, "-c", "-x", "assembler", "module.s", "-o", "module.o")
        else:
            options = AS_FLAGS if expected else ["-filetype", "obj"]
            call(folder, llvm / "clang.exe", "-cc1as", "-triple", TARGET, *options, "module.s", "-o", "module.o")
        data = native_coff(path.read_bytes())
        require(expected is None or digest(data) == expected, "changed object " + source)
        path.write_bytes(data)
        if item:
            with tempfile.TemporaryDirectory(dir=cache) as scratch:
                temp = Path(scratch) / "item"
                temp.write_bytes(data)
                try:
                    temp.rename(item)
                except FileExistsError:
                    require(item.read_bytes() == data, "cache conflict")
        return source, path, False

    objects, hits = {}, 0
    for source, path, hit in ordered(tasks, jobs, work):
        objects[source] = path
        hits += int(hit)
        if len(objects) % 25 == 0 or len(objects) == len(tasks):
            print("Checked", len(objects), "/", len(tasks), "cache hits", hits, flush=True)
    return objects


def import_libs(z, meta, root, llvm, reserve):
    """Reassemble every generated thunk, head and tail. No .a file is read."""
    wait_memory(reserve)
    api = LLVM(llvm / "libLLVM-23.dll", "windows")
    try:
        def make(names, index, hashes):
            objects = []
            for name in names:
                code = z.read("imports/" + name[:-2] + ".s")
                obj = imp.reframe(name, api.assemble(code))
                if hashes is not None:
                    require(digest(obj) == hashes[name], "changed import object " + name)
                objects.append(obj)
                folder = root / "imports" / name[:-2]
                folder.mkdir(parents=True)
                (folder / "module.s").write_bytes(code)
                (folder / "module.o").write_bytes(obj)
            result = imp.archive(objects, index, names)
            entries, actual = imp.read_archive(result)
            require([(name, data) for name, _, data in entries[2:]] == list(zip(names, objects))
                    and actual == [(i+2, key) for i, key in index], "wrong import archive")
            return result

        info = meta["imports"]
        windows = make(info["members"], info["symbols"], info["objects"])
        labels, symbols = emit.prng_recipe()
        prng = make([name for name, _ in labels], symbols, None)
        return windows, prng
    finally:
        api.close()


def rebuild_crates(meta, objects):
    for lib in meta["order"]:
        plan = meta["crates"][lib]
        items = [objects["src/" + k + ".s"].read_bytes() for k in plan["members"]]
        data = imp.archive(items, plan["symbols"])
        entries, symbols = imp.read_archive(data)
        require([blob for _, _, blob in entries[1:]] == items and
                symbols == [(i+1, key) for i, key in plan["symbols"]], "crate index changed " + lib)
        yield lib, data


def runtime(ctx, spec, objects, folder, prng, rust):
    llvm, _, call, _, _ = ctx
    args = []
    if rust:
        output = folder / "01-rust"
        output.mkdir()
        for name in spec["order"]:
            src = (rust / "lib/rustlib" / TARGET / "lib" / name).resolve(strict=True)
            require(src.is_relative_to(rust), "external runtime library")
            dst = output / name
            shutil.copyfile(src, dst)
            require(hash_path(dst) == spec["libraries"][name], "unmatched Rust runtime " + name)
            args.append("01-rust/" + name)
    else:
        shutil.copyfile(objects["support/aliases.s"], folder / "aliases.o")
        args.append("aliases.o")
        for name in spec["order"]:
            modules = [objects[u["source"]] for u in spec["units"] if u["lib"] == name]
            if modules:
                call(folder, llvm / "llvm-ar.exe", "rcsD", name, *modules)
                args.append(name)
                if name.startswith("libstd-"):
                    (folder / "libprng.a").write_bytes(prng)
                    args.append("libprng.a")
        require("libprng.a" in args, "missing regenerated standard library")
    return args


def link(ctx, folder, meta, objects, imports, rust, expected):
    llvm, gcc, call, _, _ = ctx
    folder.mkdir()
    windows, prng = imports
    (folder / DLL).parent.mkdir()
    (folder / DLL).write_bytes(windows)
    for source, name in (("support/symbols.s", "symbols.o"), ("src/elan_init.s", "elan_init.o"),
                         ("src/rust_allocator.s", "rust_allocator.o")):
        shutil.copyfile(objects[source], folder / name)
    libraries = []
    for name, data in rebuild_crates(meta, objects):
        (folder / name).write_bytes(data)
        libraries.append(name)
    libraries.extend(runtime(ctx, meta["std"], objects, folder, prng, rust))
    # Only fixed switches and already validated relative filenames enter the response file.
    (folder / "link.rsp").write_bytes(response(BEFORE + libraries + AFTER))
    call(folder, gcc / "x86_64-w64-mingw32-gcc.exe", "@link.rsp")
    exe = folder / "elan.exe"
    h = hash_path(exe)
    if expected:
        require(h == expected, "executable comparison failed: " + h)
    raw = call(folder, llvm / "llvm-readobj.exe", "--coff-imports", "elan.exe")
    dlls = sorted(set(x.decode("ascii") for x in re.findall(rb"Name: (\S+\.dll)", raw, re.I)))
    require(dlls and "bcryptprimitives.dll" in [x.lower() for x in dlls], "missing runtime import")
    (folder / "IMPORTS.txt").write_bytes(raw)
    info = dict(sha256=h, bytes=exe.stat().st_size, identical=h == meta["reference"],
                rust_libraries=20 if rust else 0, imported_dlls=dlls, assembly_units=587 if rust else 609)
    print(folder.name, h, "identical to Cargo:", info["identical"], flush=True)
    return info


def restore(args, z, meta):
    llvm, gcc = (p.resolve(strict=True) for p in (args.llvm, args.mingw))
    rust = args.rust.resolve(strict=True) if args.rust else None
    require((args.mode == "regenerated") == (rust is None), "--rust is only required for reference or both")
    require(1 <= args.jobs <= 16, "choose 1 to 16 jobs")
    require(args.regenerated_sha256 is None or args.mode != "reference" and
            re.fullmatch("[0-9a-f]{64}", args.regenerated_sha256), "wrong regenerated checksum option")
    dst = args.out.resolve()
    cache = args.cache.resolve() if args.cache else None
    inputs = [llvm.parent, gcc.parent, args.archive.resolve()] + ([rust] if rust else [])
    require(not dst.exists() and not any(dst.is_relative_to(p) for p in inputs), "new separate output required")
    if cache:
        require(not any(cache.is_relative_to(p) or p.is_relative_to(cache) for p in [dst, *inputs]),
                "choose a separate cache")
        cache.mkdir(parents=True, exist_ok=True)
    ctx = llvm, gcc, runner([gcc, llvm], args.reserve_mib), args.jobs, cache
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as scratch:
        build = Path(scratch) / "result"
        root = build / "objects"
        root.mkdir(parents=True)
        objects = assemble(z, meta, root, ctx)
        imports = import_libs(z, meta, root, llvm, args.reserve_mib)
        results = {}
        if args.mode != "reference":
            results["regenerated"] = link(ctx, build / "regenerated", meta, objects, imports,
                                           None, args.regenerated_sha256)
        if rust:
            results["reference"] = link(ctx, build / "reference", meta, objects, imports, rust, meta["reference"])
        if args.listings:
            for path in sorted(root.glob("*/*/module.o")):
                text = ctx[2](path.parent, llvm / "llvm-objdump.exe", "-dr", "--x86-asm-syntax=intel", path.name)
                (path.parent / "module.disasm.txt").write_bytes(text)
        inputs = {p.parent.relative_to(root).as_posix(): hash_path(p) for p in root.glob("*/*/module.o")}
        require(len(inputs) == 609, "incomplete assembly results")
        for name in meta["files"]:
            if name.startswith("LICENSES/"):
                path = build / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(z.read(name))
        (build / "BUILD.json").write_bytes(stable(dict(schema=1, target=TARGET, archive=args.sha256,
            reference=meta["reference"], imports=digest(imports[0]), prng=digest(imports[1]),
            objects=inputs, programs=results)))
        build.rename(dst)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    modes = p.add_subparsers(dest="action", required=True)
    check = modes.add_parser("check")
    build = modes.add_parser("restore")
    for command in (check, build):
        command.add_argument("archive", type=Path)
        command.add_argument("--sha256", required=True, help="expected digest from a trusted build")
    for key in ("out", "llvm", "mingw"):
        build.add_argument("--" + key, type=Path, required=True)
    build.add_argument("--mode", choices=("regenerated", "reference", "both"), default="regenerated")
    build.add_argument("--rust", type=Path, help="pinned Rust runtime for reference mode")
    build.add_argument("--regenerated-sha256", help="optional digest of a prior regenerated link")
    build.add_argument("--cache", type=Path)
    build.add_argument("--listings", action="store_true")
    build.add_argument("--reserve-mib", type=int, default=4096)
    build.add_argument("--jobs", type=int, default=2)
    args = p.parse_args()
    require(hash_path(args.archive) == args.sha256, "wrong source archive digest")
    with zipfile.ZipFile(args.archive) as z:
        meta = inspect(z)
        if args.action == "restore":
            restore(args, z, meta)
        else:
            print(SUMMARY, len(meta["files"]), "verified files", args.sha256)


if __name__ == "__main__":
    main()
