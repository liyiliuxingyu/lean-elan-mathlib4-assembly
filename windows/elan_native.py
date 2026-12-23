#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reassemble the target Rust units and relink a locally produced GNU Windows binary.

Only use a trusted Cargo build and the link-args output of that exact build.
Archives contain Rust metadata and sometimes native C dependencies. Replace
the verified codegen members in place, preserving all archive index offsets.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import elan_c
from rebuild_sdk import wait_memory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from assembly_export import AS_FLAGS, canonical, digest, normalize, require

TARGET = "x86_64-pc-windows-gnu"
ELAN_LIBS = {"elan", "elan_dist", "elan_utils", "download"}


def fuse_rex64(data):
    """Encode LLVM's Win64 tail jumps with one REX.W{X,B} prefix.

    llvm-mc treats the printed 'rex64' as a standalone 0x48. With an
    extended register the following JMP adds another REX, changing branch
    distances, alignment and unwind offsets. Only lower explicit register
    and constant-address forms. Never extract bytes from the direct .o.
    """
    if b"rex64" not in data:
        return data, 0
    count = 0
    registers = "rax rcx rdx rbx rsp rbp rsi rdi r8 r9 r10 r11 r12 r13 r14 r15".split()

    def jump(match):
        nonlocal count
        arg = match[1].decode("ascii").strip()
        if not re.search(r"\br(?:[89]|1[0-5])\b", arg):
            return match[0]
        if arg in registers:
            code = bytes([0x49, 0xff, 0xe0 | (registers.index(arg) & 7)])
        else:
            mem = re.fullmatch(r"qword ptr \[(r\w+)(?: \+ (r\w+))?(?: ([+-]) (\d+))?\]", arg)
            require(mem and mem[1] in registers and (not mem[2] or mem[2] in registers),
                    "unrecognized extended-register jump: " + arg)
            base = registers.index(mem[1])
            index = registers.index(mem[2]) if mem[2] else None
            require(index != 4, "rsp is not a valid index")
            disp = int((mem[3] or "+") + (mem[4] or "0"))
            require(-(1 << 31) <= disp < 1 << 31, "displacement outside signed 32-bit range")
            prefix = 0x48 | (base >> 3) | (2 if index is not None and index >= 8 else 0)
            sib = index is not None or base & 7 == 4
            size = 0 if disp == 0 and base & 7 != 5 else (1 if -128 <= disp < 128 else 4)
            modrm = {0: 0x20, 1: 0x60, 4: 0xa0}[size] | (4 if sib else base & 7)
            code = bytes([prefix, 0xff, modrm])
            if sib:
                code += bytes([((4 if index is None else index & 7) << 3) | (base & 7)])
            code += disp.to_bytes(size, "little", signed=True)
        count += 1
        return (b"\t.byte\t" + b", ".join(b"0x%02x" % n for n in code)
                + b"\t# fused REX.W: " + match[0].strip())

    result = re.sub(rb"(?m)^[ \t]*rex64[ \t]+jmp[ \t]+([^#\r\n]+)", jump, data)
    return result, count


def rust_arguments(data):
    # rustc --print link-args quotes each argument; no shell is involved.
    decoder = json.JSONDecoder()
    line = data.strip()
    result = []
    while line:
        text, n = decoder.raw_decode(line)
        require(isinstance(text, str) and text and not any(c in text for c in "\r\n\0"),
                "invalid linker argument")
        result.append(text)
        line = line[n:].lstrip()
    require(result and result[0] in ("x86_64-w64-mingw32-gcc", "gcc") and result.count("-o") == 1
            and "-Wl,--no-insert-timestamp" in result, "expected GNU Windows link arguments")
    return result[1:]


def rearchive(raw, before, after):
    """Locate a complete ar member, never a pattern inside another member."""
    require(len(before) == len(after) and normalize(before, "windows") == normalize(after, "windows"),
            "cannot replace a different object in place")
    positions = []
    count = 0
    for name, pos, item in elan_c.members(raw):
        if name.endswith(".o") and item == before:
            positions.append(pos)
        count += 1
    require(len(positions) == 1, "missing or ambiguous Rust archive member")
    pos, = positions
    return raw[:pos] + after + raw[pos + len(before):], pos, count


def windows_env(tool_dirs, tmp):
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC", "PROCESSOR_ARCHITECTURE")
           if k in os.environ}
    env.update(PATH=os.pathsep.join(map(str, [*tool_dirs, Path(env["SystemRoot"]) / "System32"])),
               HOME=str(tmp), TEMP=str(tmp), TMP=str(tmp), TMPDIR=str(tmp), USERPROFILE=str(tmp))
    return env


def response(args):
    return "".join('"' + k.replace("\\", "\\\\").replace('"', '\\"') + '"\n' for k in args).encode()


def assemble(args, root, src, target, tc, llvm, gcc, recipe):
    assembly = root / "assembly"
    assembly.mkdir()
    libraries = root / "libraries"
    libraries.mkdir()
    env = windows_env([gcc, tc / "bin", llvm], root)

    def run(program, *argv, cwd=root):
        wait_memory(args.reserve_mib)
        p = subprocess.run([program, *argv], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=2400)
        if p.returncode:
            raise RuntimeError(f"{program.name} returned {p.returncode}: {p.stderr[:1400]!r}")
        return p.stdout

    units, paths, native_units = {}, {}, {}
    context = None
    if args.captures:
        src_objects = args.captures.resolve(strict=True)
        cache = args.cache.resolve()
        require(not cache.is_relative_to(src_objects), "use a separate object cache")
        context = (elan_c.collect(src_objects), cache, gcc, llvm, args.reserve_mib, native_units)

    def unit(key, asm, obj, kind):
        require(re.fullmatch(r"[a-zA-Z0-9_][A-Za-z0-9_.-]*", key) and key not in units, "bad unit name")
        folder = assembly / key
        folder.mkdir()
        if kind == "allocator":
            bc = obj.with_suffix(".bc")
            run(llvm / "llc.exe", "-O3", "-x86-asm-syntax=intel", bc, "-o", "module.s", cwd=folder)
        else:
            (folder / "module.s").write_bytes(asm.read_bytes())
        emitted = (folder / "module.s").read_bytes()
        asm_data, fused = fuse_rex64(emitted)
        if fused:
            (folder / "emitted.s").write_bytes(emitted)
            (folder / "module.s").write_bytes(asm_data)
        require(b".intel_syntax noprefix" in asm_data, "missing Intel syntax for " + key)
        run(llvm / "clang.exe", "-cc1as", "-triple", TARGET, *AS_FLAGS, "module.s", "-o", "module.o",
            cwd=folder)
        path = folder / "module.o"
        new, direct = path.read_bytes(), obj.read_bytes()
        require(normalize(new, "windows") == normalize(direct, "windows"),
                f"{key}: COFF differs {len(new)} vs {len(direct)}")
        report = run(llvm / "llvm-objdump.exe", "-dr", "--x86-asm-syntax=intel", "module.o", cwd=folder)
        (folder / "module.disasm.txt").write_bytes(report)
        units[key] = dict(kind=kind, assembly=digest(asm_data), assembly_bytes=len(asm_data),
                          emitted=digest(emitted), fused_rex64=fused,
                          listing=digest(report), object=digest(new), direct=digest(direct),
                          object_bytes=len(new), normalized=digest(normalize(new, "windows")))
        return path, direct, new

    command = rust_arguments(recipe.read_text(encoding="utf-8"))
    index = command.index("-o") + 1
    direct_exe = Path(command[index]).resolve(strict=True)
    require(direct_exe.is_relative_to(target) and direct_exe.suffix == ".exe", "unexpected main program")
    name = direct_exe.name
    stem = direct_exe.stem.replace("-", "_")
    require(stem == "elan_init" or args.probe, "expected elan-init.exe")
    std, crates, replacements = [], set(), 0
    for i, item in enumerate(command):
        if not item.lower().endswith((".rlib", ".o")) or item.startswith("-"):
            continue
        file = (src / item).resolve(strict=True)
        if file.is_relative_to(tc):
            std.append(file.name)
            continue
        require(file.is_relative_to(target), "external input object: " + item)
        if file.suffix == ".rlib":
            lib = file.stem.removeprefix("lib")
            crate, _, build_id = lib.rpartition("-")
            require(re.fullmatch(r"[0-9a-f]{16}", build_id), "unexpected Rust library " + lib)
            asm = file.with_name(lib + ".s")
            obj = file.with_name(lib + ".o")
            out, before, new = unit(lib, asm, obj, "crate")
            data, offset, count = rearchive(file.read_bytes(), before, new)
            data, native, stubs = elan_c.replace(data, offset, context)
            target_lib = libraries / file.name
            with target_lib.open("xb") as f:
                f.write(data)
            command[i] = str(target_lib)
            units[lib].update(archive=digest(data), offset=offset, members=count,
                              native=native, import_stubs=stubs)
            paths[lib] = target_lib
            crates.add(crate)
        elif file.name == "symbols.o":
            headers = run(llvm / "llvm-readobj.exe", "--sections", file)
            sizes = re.findall(rb"RawDataSize: (\d+)", headers)
            require(sizes and all(int(v) == 0 for v in sizes), "unexpected data in symbol anchor")
            continue
        else:
            require(file.name.endswith(".rcgu.o"), "unexpected input object " + item)
            asm = file.with_suffix(".s")
            # With separate rustc invocations, only the main .s uses the crate
            # name. The allocator shim still has its own saved bitcode unit.
            if not asm.is_file() and "-cgu." in file.name:
                asm = file.with_name(stem + ".s")
            kind = "entry" if asm.is_file() else "allocator"
            key = stem if kind == "entry" else "rust_allocator"
            out, _, _ = unit(key, asm, file, kind)
            command[i] = str(out)
            paths[key] = out
        replacements += 1
        if replacements <= 5 or replacements % 10 == 0:
            print("Reassembled", replacements, file.name, flush=True)
    require(std and stem in units and "rust_allocator" in units and
            (args.probe or ELAN_LIBS <= crates), "missing workspace or runtime units")
    native_count = sum(len(u.get("native", ())) for u in units.values())
    if context is not None:
        require(args.probe or native_count > 0, "no native library members reassembled")
        for stamp, meta in native_units.items():
            dst = assembly / ("c-" + stamp)
            shutil.copytree(cache / stamp, dst)
            for field, path in (("object", "module.o"), ("assembly", "module.s"),
                                ("listing", "module.disasm.txt")):
                require(digest((dst / path).read_bytes()) == meta[field], "changed native cache file")
            units[dst.name] = meta
        print("Reassembled", native_count, "native members,",
              len(native_units), "distinct COFF inputs", flush=True)
    output = root / name
    command[index] = str(output)
    command.append("-Wl,-Map," + str(root / "link.map"))
    params = root / "relink.rsp"
    params.write_bytes(response(command))
    run(gcc / "x86_64-w64-mingw32-gcc.exe", "@" + str(params), cwd=src)
    linked = (root / "link.map").read_bytes().replace(b"\\", b"/")
    for key, path in paths.items():
        require(path.as_posix().encode() in linked, "no link record: " + key)
    binary = output.read_bytes()
    original = direct_exe.read_bytes()
    require(binary == original, f"binary differs: {digest(binary)} vs {digest(original)}")
    if not args.probe:
        # The rustc link recipe uses elan_init.exe. Cargo presents elan-init.exe.
        # Validate both copies and keep Cargo's file name after the comparison.
        cargo = target / TARGET / "release/elan-init.exe"
        require(cargo.read_bytes() == binary, "different packaged Cargo binary")
        if name != cargo.name:
            name = cargo.name
            output.rename(root / name)
    imports = run(llvm / "llvm-readobj.exe", "--coff-imports", name)
    (root / "IMPORTS.txt").write_bytes(imports)
    report = dict(target=TARGET, executable=name, exe_sha256=digest(binary), bytes=len(binary),
                  imported_dlls=sorted(set(x.decode() for x in re.findall(rb"Name: (\S+\.dll)", imports, re.I))),
                  std_inputs=std, units=units, reassembled=replacements, native_members=native_count,
                  native_reassembled=native_count if context is not None else 0,
                  distinct_native=len(native_units),
                  assembly_bytes=sum(v["assembly_bytes"] for v in units.values()),
                  object_bytes=sum(v["object_bytes"] for v in units.values()))
    (root / "BUILD.json").write_bytes(canonical(report))
    print("Identical executable", len(binary), digest(binary), len(units), "units", flush=True)


def build(args):
    require(os.name == "nt" and 0 <= args.reserve_mib <= 1048576, "use Windows and a valid MiB reserve")
    require(bool(args.captures) == bool(args.cache), "provide --captures and --cache together")
    paths = [k.resolve(strict=True) for k in (args.source, args.target, args.rust, args.llvm,
                                             args.mingw, args.recipe)]
    out = args.out.resolve()
    require(not out.exists() and not any(out.is_relative_to(k) for k in paths), "use new separate --out")
    if args.captures:
        require(not any(out.is_relative_to(p.resolve()) or p.resolve().is_relative_to(out)
                        for p in (args.cache, args.captures)), "keep results separate from native inputs")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        staging = Path(tmp) / "build"
        staging.mkdir()
        assemble(args, staging, *paths)
        staging.rename(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "target", "rust", "llvm", "mingw", "recipe", "out"):
        p.add_argument("--" + name, required=True, type=Path)
    p.add_argument("--captures", type=Path, help="native compiler captures made by emit_assembly.rs")
    p.add_argument("--cache", type=Path, help="persistent, verified native COFF cache")
    p.add_argument("--reserve-mib", type=int, default=4096)
    p.add_argument("--probe", action="store_true", help="accept a local test crate")
    build(p.parse_args())
