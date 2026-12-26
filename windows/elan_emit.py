# SPDX-License-Identifier: Apache-2.0
"""Prepare assembly recipes from the *trusted*, locally built Elan 4.2.4 tree."""
from pathlib import Path
import re

from elan_c import members, native_coff
from elan_native import AS_FLAGS, ELAN_LIBS, TARGET, fuse_rex64, rust_arguments
from elan_imports import IMPORT, IMPORT_SHA, PRNG, coff, emit, import_label, read_archive
from rebuild_sdk import digest, hash_path, require

RLIB = re.compile(r"lib([a-zA-Z_0-9]+)-[a-f0-9]{16}\.rlib")
BUILTIN = "libcompiler_builtins-"


def link_inputs(root, report):
    # Extract names and order, never execute commands or accept flags from the log.
    args = rust_arguments((root / "link.txt").read_text(encoding="utf-8"))
    crates = {f"lib{k}.rlib" for k, v in report["units"].items() if v["kind"] == "crate"}
    libs = [Path(arg).name for arg in args if not arg.startswith("-") and arg.endswith(".rlib")]
    require(len(set(libs)) == len(libs) and set(libs[:len(crates)]) == crates
            and libs[len(crates):] == report["std_inputs"] and all(RLIB.fullmatch(k) for k in libs)
            and ELAN_LIBS <= {RLIB.fullmatch(k)[1] for k in crates}, "wrong Elan library order")
    dirs = [Path(a) for a in args if "windows_x86_64_gnu-" in a and a.endswith("lib")]
    require(len(dirs) == 1, "missing Windows import directory")
    imp = (dirs[0] / IMPORT).resolve(strict=True)
    require(hash_path(imp) == IMPORT_SHA, "unexpected Windows import library")
    syms = [(root / "source" / a).resolve(strict=True) for a in args if Path(a).name == "symbols.o"]
    require(len(syms) == 1 and syms[0].is_relative_to((root / "target").resolve(strict=True)),
            "anchor must belong to this build")
    text = (root / "native/link.map").read_text(encoding="utf-8", errors="replace")
    inputs = text.split("Discarded input sections")[0].split("Allocating common symbols")[0]
    used = {}
    for lib, member in re.findall(r"(?:^|[\\/])([^ /\\\r\n()]+\.(?:rlib|a))\(([^()]+?)\)",
                                  inputs, re.MULTILINE | re.IGNORECASE):
        used.setdefault(lib, set()).add(member)
    return libs[:len(crates)], imp, syms[0], used


def crate_recipe(raw, key, info):
    entries, index = read_archive(raw)
    offsets = {info["offset"]: key}
    for entry in info["native"]:
        offsets[entry["offset"]] = "c-" + entry["normalized"]
    order, mapping = [], {}
    for i, (name, pos, _) in enumerate(entries):
        if pos in offsets:
            mapping[i] = len(order)
            order.append(offsets[pos])
        else:
            require(name in ("/", "//", "lib.rmeta", "lib.rmeta-link") or name in info["import_stubs"],
                    "unrecognized non-code member " + name)
    require(len(order) == len(offsets) == 1+len(info["native"]), "incomplete Rust archive " + key)
    return dict(members=order, symbols=[[mapping[i], k] for i, k in index if i in mapping])


def anchors(data):
    sections, table = coff(data)
    require(all(not v and not r for _, v, _, r in sections), "data in Rust symbol anchor")
    rows = [(k, ty) for k, _, idx, ty, storage in table if storage == 2 and idx == 0]
    require(rows and all(re.fullmatch("[A-Za-z_0-9]+", k) and ty in (0, 32) for k, ty in rows),
            "unsupported anchor symbol")
    return (".intel_syntax noprefix\n.text\n" + "".join(
        f".globl {k}\n.def {k}; .scl 2; .type {ty}; .endef\n" for k, ty in dict.fromkeys(rows))).encode()


def import_recipe(data, selected, add):
    entries, index = read_archive(data)
    mapping, order, labels, hashes = {}, [], {}, {}
    for i, (name, _, original) in enumerate(entries):
        if name in selected:
            require(not name.startswith(PRNG), "unexpected import prefix")
            label = import_label(name, original)
            add("imports/" + name[:-2] + ".s", emit(name, label))
            mapping[i] = len(order)
            order.append(name)
            labels[name], hashes[name] = label, digest(original)
    require(len(selected) == len(order) == 275 and set(order) == selected, "incomplete Windows imports")
    return dict(members=order, labels=labels, objects=hashes,
                symbols=[[mapping[i], s] for i, s in index if i in mapping])


def prng_recipe():
    labels = [(PRNG + key + ".o", label) for key, label in
              (("t", "bcryptprimitives.dll"), ("h", ""), ("s00000", "ProcessPrng"))]
    return labels, [[0, "__libprng_a_iname"], [1, "_head_libprng_a"],
                    [2, "ProcessPrng"], [2, "__imp_ProcessPrng"]]


def symbols(data):
    sections, rows = coff(data)
    bitcode = next((blob for key, blob, _, _ in sections if key == ".llvmbc"), None)
    return (bitcode, {k for k, _, idx, _, c in rows if c == 2 and idx > 0},
            {k for k, _, idx, _, c in rows if c == 2 and idx == 0})


def standard(rust, std, used, llvm, scratch, call, add):
    """Regenerate linked library code and close new compiler-builtins references."""
    libdir = rust / "lib/rustlib" / TARGET / "lib"
    require(len(std) == 20 and std[-1].startswith(BUILTIN), "unexpected Rust runtime libraries")
    entries, extra, aliases, hashes = [], {}, [], {}
    dependencies, exports = set(), set()

    def unit(lib, member, bc, prior):
        require(bc and bc.startswith(b"BC\xc0\xde") and len(entries) < 64,
                "missing embedded LLVM bitcode for " + member)
        index = len(entries)
        cwd = scratch / f"u{index:02}"
        cwd.mkdir()
        (cwd / "module.bc").write_bytes(bc)
        raw = call(cwd, llvm / "llc.exe", "-O3", "-x86-asm-syntax=intel", "module.bc", "-o", "-")
        source, fixes = fuse_rex64(raw)
        require(b".intel_syntax noprefix" in source, "unexpected Rust assembly")
        key = f"std/u{index:02}.s"
        add(key, source)
        (cwd / "module.s").write_bytes(source)
        generated = native_coff(call(cwd, llvm / "clang.exe", "-cc1as", "-triple", TARGET,
                                     *AS_FLAGS, "module.s", "-o", "-"))
        _, defined, needed = symbols(generated)
        for sym in sorted(prior - defined):
            require(re.fullmatch(r"__imp_\w+", sym, re.ASCII) and sym[6:] in defined,
                    "unresolved runtime symbol " + sym)
            aliases.append(sym)
        dependencies.update(needed)
        exports.update(defined)
        entries.append(dict(lib=lib, member=member, source=key, object=digest(generated),
                            bitcode=digest(bc), fused=fixes))
        print("Regenerated", index+1, key, lib, flush=True)

    for filename in std:
        path = (libdir / filename).resolve(strict=True)
        require(path.is_relative_to(rust), "external Rust library")
        raw = path.read_bytes()
        hashes[filename] = digest(raw)
        live = used.get(filename, set())
        for member, _, blob in members(raw):
            if not member.endswith((".o", ".obj")):
                continue
            if member not in live and not filename.startswith(BUILTIN):
                continue
            bc, defined, _ = symbols(blob)
            if filename.startswith(BUILTIN):
                for k in defined:
                    extra[k] = member, bc
            if member in live and bc:
                unit(filename, member, bc, defined)
    require(len(entries) == 15 and len(aliases) == len(set(aliases)) == 36,
            "unexpected Rust code generation or import aliases")
    add("support/aliases.s", (".intel_syntax noprefix\n.data\n.balign 8\n" + "".join(
        f".globl {k}\n{k}:\n\t.quad {k[6:]}\n" for k in aliases)).encode("ascii"))
    while True:
        missing = (dependencies - exports) & extra.keys()
        if not missing:
            break
        items = dict(extra[k] for k in sorted(missing))
        for name, bc in sorted(items.items()):
            require(not any(row["member"] == name for row in entries), "unresolved compiler builtin")
            unit(std[-1], name, bc, set())
    require(len(entries) == 18, "different runtime dependency set")
    return dict(order=std, libraries=hashes, units=entries, aliases=len(aliases))
