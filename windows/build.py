#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the existing assembly sources as 64-bit Windows console programs."""
import argparse
import concurrent.futures
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
WIN = ROOT / "windows"
INCLUDES = [ROOT / name for name in ("lean/frontend", "lean4", "mathlib4", "elan", "windows")]
RDATA = '.section .rdata,"dr"'
SECTION = re.compile(r'^(\s*(?:\w+:\s*)?)\.(pushsection|section|popsection|text|data|bss)\b(.*)$')


def expand(path):
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r'^\s*\.include\s+"([^"]+)"', line)
        if match:
            choices = [p / match[1] for p in [path.parent, ROOT, *INCLUDES]]
            source = next((p for p in choices if p.is_file()), None)
            if not source:
                raise FileNotFoundError(f"{path}: cannot find {match[1]}")
            yield from expand(source)
        else:
            yield line


def coff(path):
    """Map ELF metadata and section switches to MinGW GAS, keeping data separate."""
    current = ".text"
    stack = []
    for line in expand(path):
        if re.match(r'^\s*\.(?:type|size|hidden|cfi_\w+|section\s+\.note\.GNU-stack)(?=\s|,|$)', line):
            continue
        line = re.sub(r'^(\s*)syscall\b', r'\1call win_syscall', line)
        # Keep the literal suffix in ELF symbol names emitted by lean-elf.
        line = re.sub(r"(?<=\w)@PLT(?=\s|$)", "", line).replace("OFFSET FLAT:", "OFFSET ")
        match = SECTION.match(line)
        if match:
            prefix, directive, tail = match.groups()
            if directive == "popsection":
                current = stack.pop()
            else:
                name = tail.strip().split(",")[0].split()[0] if directive.endswith("section") else "." + directive
                if directive == "pushsection":
                    # The macros that write string pools are expanded inside
                    # a read-only descriptor table, even if defined in .text.
                    stack.append(RDATA if name.startswith(".rodata.") else current)
                if name in (".text", ".bss", ".data"):
                    current = name
                elif name in (".rodata", ".data.rel.ro"):
                    current = RDATA
                elif name.startswith(".rodata."):
                    current = '.section .rdata$' + name[8:] + ',"dr"'
                else:
                    current = '.section ' + name + ',"dr"'
            line = prefix + current
        yield line
    if stack:
        raise ValueError(f"unmatched pushsection in {path}")


def run(*cmd, **kw):
    return subprocess.run([str(x) for x in cmd], check=True, **kw)


RUNTIME = """core-check nat-compare name-basic hash utf8 utf8-extra kernel-data
    expr-data expr-app expr-shift expr-replace expr-beta expr-shape expr-recognize
    expr-head-beta expr-binders level-traverse level-compare mix-hash expr-construct
    level-construct array-core standalone-memory nat-arith closure string-core"""
FRONT = "main lexer parser types implicit prelude checker"
READER = "olean_read olean_index"
TERM = "olean_term olean_term_data replay replay_statement prop_decide"
LGZ = "mathlib4/lgz_decode mathlib4/lgz_expr_data lean4/hash"
ZSTD = "ltar_zstd_stream zstd zstd_xxh64 zstd_huff zstd_fse zstd_sequences"
ELAN_SELECT = "select_toolchain leanpkg_version settings_default"
ELAN_BINARY = "binary_path lowercase toolchain_desc path"
ELAN = """manager cached_channel gc gc_args gc_roots dump_state proxy_args command_args
    command command_state manager_exec install release_archive release_tar uninstall
    remove_directory toolchain_list toolchain_order set_default settings_write override
    override_args show show_version show_terminal gzip inflate setup"""
ALIASES = "lean lake leanc leanchecker leanmake leanpkg elan-init".split()


def build(out, prefix, jobs, tests, images=None, with_linker=False, native=None):
    # Image builds consume a trusted, complete kit and require an empty
    # destination. The ordinary build still accepts incremental updates.
    if native is not None:
        from self_link import Native
        if images is not None or not tests or (out.exists() and any(out.iterdir())):
            raise ValueError("use --tests and a new output directory with --native-link")
        with_linker = True
        images = Native(native)
    elif with_linker and (images is not None or not tests or (out.exists() and any(out.iterdir()))):
        raise ValueError("use --tests and a new output directory with --with-linker")
    elif images is not None:
        from tool_images import Rebuild
        if not tests or (out.exists() and any(out.iterdir())):
            raise ValueError("use --tests and a new output directory with --from-images")
        images = Rebuild(images)
    obj = out / "obj"
    for d in (obj, out / "bin", out / "elan", out / "test"):
        d.mkdir(parents=True, exist_ok=True)
    assembler, linker, objcopy, nm = (prefix + n for n in ("as", "ld", "objcopy", "nm"))
    tasks = {}
    targets = {}

    def add(name, *defs):
        src = ROOT / (name + ".s")
        stem = name.replace("/", "-") + "".join("-" + d for d in defs)
        dest = obj / (stem + ".o")
        tasks[dest] = (src, defs)
        return dest

    def group(folder, names, *defs):
        return [add(folder + "/" + name, *defs) for name in names.split()]

    def assemble(item):
        dest, (src, defs) = item
        generated = dest.with_suffix(".s")
        source = (src.read_text(encoding="utf-8") if src.parent == WIN or src == ROOT / "tests/export/leaf.s"
                  else "\n".join(coff(src)) + "\n")
        if src.parent != WIN and generated.exists() and dest.exists() and generated.read_text(encoding="utf-8") == source:
            # The two manifests are read by .incbin at assembly time.
            if src.stem != "cache_manifest":
                return
        generated.write_bytes(source.encode("utf-8"))
        dest.unlink(missing_ok=True)
        run(assembler, "--64", "-I", ROOT / "mathlib4", "-I", WIN, "-I", ROOT,
            *(s for d in ["WIN64", *defs] for s in ("--defsym", d + "=1")),
            "-o", dest, generated)

    def target(name, *groups):
        targets[name] = list(dict.fromkeys(p for g in groups for p in g))

    shim = [add("windows/system")]
    rt = group("lean4", RUNTIME)
    prop = group("lean/frontend", FRONT)
    core = group("lean/frontend", "main lexer core", "CORE_CHECK")
    u64 = group("lean/frontend", "main lexer", "U64_COMPILER") + [add("lean4/uint64-compiler")]
    auto = add("lean/frontend/main", "CORE_CHECK", "LEAN_COMMAND")
    libraries = {"prop": [add("lean/frontend/main", "PROP_BUFFER"), *prop[1:]], "u64": u64}
    bundles = [obj / (n + "-bundle.o") for n in libraries]
    target("bin/lean", [add("lean4/lean-command"), auto], core[1:], bundles, rt)
    target("bin/lean-check", prop)
    target("bin/lean-core-check", core, rt)
    target("bin/lean-u64-compile", u64)
    target("bin/lean-runtime-check", group(
        "lean4", "closure-test closure standalone-memory string-core hash utf8 nat-arith"))
    target("bin/lean-object", [add("windows/lean-object"), add("mathlib4/sha256")])
    target("bin/lean-assemble", [add("windows/lean-assemble"), add("mathlib4/sha256")])
    target("bin/lean-pack", [add("windows/lean-pack"), add("mathlib4/sha256")])
    if with_linker:
        target("bin/lean-link", [add("windows/lean-link"), add("mathlib4/sha256")])
    target("bin/lean-math-check", [add("tests/export/leaf"), add("windows/lean-math")])
    m = lambda names: group("mathlib4", names)
    proof = m("verify nat_succ_injective")
    target("bin/selftest", proof, m("selftest"))
    target("bin/export-lean", proof, m("export_lean"))
    target("bin/mathlib-pairing", m("pairing_cli pairing_nat"))
    target("bin/mathlib-v5", m("module_v5 catalog_input catalog_memory"))
    lgz = [add(p) for p in LGZ.split()]
    archive = (m("ltar_directory catalog_archive zstd_dict " + READER + " " + ZSTD)
               + lgz + [add("lean4/utf8")])
    target("bin/lean-cache-check", [add("lean4/cache-check")], archive, m("olean_term_data olean_search_path"), rt)
    target("bin/lean-v5-check", [add("lean4/cache-check", "CACHE_V5")],
           group("mathlib4", "olean_read olean_term_data olean_index olean_search_path", "CACHE_V5"),
           m("catalog_input catalog_memory"), rt)
    target("bin/mathlib-lgz", m("lgz_cli"), lgz)
    common = m("replay_module olean_imports catalog_input catalog_memory " + TERM)
    target("bin/mathlib-olean", group("mathlib4", "olean_cli olean_read", "OLEAN_V5_METADATA"),
           m("olean_graph olean_search_path olean_index"), common)
    target("bin/mathlib-catalog", archive, m("catalog_cli catalog_build catalog_index "
           "catalog_save catalog_memory catalog_key catalog_input " + TERM))
    target("bin/mathlib-ltar", archive, common, [add("elan/remove_directory")],
           m("cache_restore_module cache_core cache_manifest cache_snapshot sha256 "
             "cache_import_visit ltar ltar_restore ltar_member"))
    e = lambda names: group("elan", names)
    binary = e(ELAN_BINARY) + [add("lean4/utf8")]
    target("elan/elan-asm-descriptor", e("descriptor_cli toolchain_desc"))
    target("elan/elan-asm-run", e("run_proxy"), binary)
    target("elan/elan-asm-proxy", [add("elan/run_proxy", "AUTO_SELECT")], e(ELAN_SELECT), binary)
    target("elan/elan", e(ELAN), e(ELAN_SELECT), binary, m(ZSTD),
           [add("elan/run_proxy", "MANAGER_LAUNCH")])
    if tests:
        if images is None:
            INCLUDES.append(obj)
            with (obj / "nat-arith-vectors.inc").open("wb") as f:
                run(sys.executable, ROOT / "lean4/nat-arith-test.py", stdout=f)
        for name in ("core-check", "core-level", "env", "standalone-memory", "array-core", "nat-arith",
                     "level-construct", "hash", "utf8", "utf8-extra", "kernel-data"):
            deps = [add("lean4/kernel-data")] if name == "kernel-data" else rt
            target("test/" + name, [add("lean4/" + name + "-test")], deps)
        target("test/olean", m("olean_test " + READER))
        target("test/descriptor", e("test_toolchain_desc toolchain_desc"))
        target("test/settings", e("test_settings_default settings_default toolchain_desc"))

    def plan(item):
        name, objects = item
        standalone = name == "bin/lean-math-check"
        entry = "export_entry" if standalone else "win_start"
        helpers, libraries = ([], []) if standalone else (shim, ["-lshell32", "-lbcrypt"])
        if name in ("bin/lean-object", "bin/lean-assemble", "bin/lean-pack", "bin/lean-link"):
            helpers, libraries = [], ["-lshell32"]
        return name + ".exe", entry, helpers + objects, libraries

    planned = [plan(item) for item in targets.items()]
    if with_linker:
        # Prefix external definitions at PE link time. Each group uses
        # its original objects, including references to the shared host.
        combined = {obj / (key + "-bundle.o"): ["--group", key, *members, "--end"]
                    for key, members in libraries.items()}
        expanded = {}
        rows = ["path\tentry\tobjects"]
        for path, entry, objects, _ in planned:
            arguments = [arg for p in objects for arg in combined.get(p, [p])]
            expanded[path] = arguments
            names = " ".join(x.name if isinstance(x, Path) else x for x in arguments)
            rows.append(f"{path}\t{entry}\t{names}")
        layout = ("\n".join(rows) + "\n").encode("ascii")
        if native is not None:
            images.check_plan(layout)
        with (out / "LINKS.tsv").open("xb") as stream:
            stream.write(layout)

    def link(item):
        path, entry, objects, libraries = item
        if native is not None:
            images.link(out, path, entry, expanded[path])
            return
        run(linker, "-m", "i386pep", "--subsystem", "console:6.1", "--major-os-version", "6",
            "--minor-os-version", "1", "--stack", "33554432,4194304", "--no-insert-timestamp",
            "--dynamicbase", "--nxcompat", "--disable-high-entropy-va", "-s", "-e", entry,
            "-o", out / path, *objects, "-lkernel32", *libraries)

    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        if images is not None:
            expected = set(tasks)
            if native is None:
                # The earlier kit supplies four intermediates for GNU ld.
                expected |= set(bundles) | {obj / (k + "-raw.o") for k in libraries}
            images.assemble(pool, expected)
        else:
            list(pool.map(assemble, tasks.items()))
            for key, members in libraries.items():
                # The three lexers have colliding private symbols. Rename only
                # definitions, preserving references to the host call bridge.
                temp = obj / (key + "-raw.o")
                run(linker, "-m", "i386pep", "-r", "-o", temp, *members)
                defined = run(nm, "-g", "--defined-only", temp, stdout=subprocess.PIPE).stdout
                syms = [line.split()[-1].decode("ascii") for line in defined.splitlines() if line]
                rename = obj / (key + "-names.txt")
                rename.write_bytes("".join(f"{s} {key}_{s}\n" for s in syms).encode("ascii"))
                run(objcopy, "--redefine-syms", rename, temp, obj / (key + "-bundle.o"))
        list(pool.map(link, planned))
    for name in ALIASES:
        shutil.copyfile(out / "elan/elan.exe", out / "elan" / (name + ".exe"))
    if images is not None:
        images.check(out)
    print(f"Built {len(targets)} programs and {len(ALIASES)} Elan aliases in {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "build/windows")
    parser.add_argument("--prefix", default="" if os.name == "nt" else "x86_64-w64-mingw32-")
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--tests", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--from-images", type=Path, metavar="KIT",
                      help="assemble a trusted LeanAsm-Self-Rebuild kit with lean-assemble, link using ld")
    mode.add_argument("--with-linker", action="store_true",
                      help="also build lean-link and save the link order for the native kit")
    mode.add_argument("--native-link", type=Path, metavar="KIT",
                      help="use a trusted LeanAsm-Assembly-Build kit for both assembly and PE linking")
    options = parser.parse_args()
    build(options.out.resolve(), options.prefix, options.jobs, options.tests, options.from_images,
          options.with_linker, options.native_link)
