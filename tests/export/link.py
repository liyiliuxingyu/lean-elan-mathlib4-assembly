#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Link 12 leaf functions from two trusted exports or an indexed Linux library.

Reassemble complete modules and compare the resulting objects to the ZIPs.
Keep only the named leaf sections for the test. Do not link or run the
module initializers. This script produces a binary but never executes it.
"""
import argparse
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
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from assembly_export import AS_FLAGS, TRIPLE, digest, normalize, require

SELECT = {
    "sdk": {
        "Init.Data.UInt.Basic": ("l_UInt8_toAsciiLower", "l_UInt8_toAsciiUpper",
                                 "l_instMinUInt64___lam__0", "l_instMaxUInt64___lam__0"),
    },
    "mathlib": {
        "Mathlib.Data.Bool.Basic": ("lp_mathlib_Bool_xor3", "lp_mathlib_Bool_carry"),
        "Mathlib.Data.UInt": tuple("lp_mathlib_UInt8_" + x for x in
                                   ("isASCIIUpper", "isASCIILower", "isASCIIAlpha", "isASCIIDigit",
                                    "isASCIIAlphanum", "toChar")),
    },
}


def load_selected(path, kind):
    with zipfile.ZipFile(path) as z:
        build = json.loads(z.read("BUILD.json"))
        cfg = build["configuration"]
        platform = build["platform"]
        require(build["kind"] == kind and TRIPLE[platform] == cfg["target"]
                and cfg["assembler"] == AS_FLAGS, f"unexpected configuration: {path}")
        raw = z.read("INDEX.tsv")
        require(digest(raw) == build["index_sha256"], f"wrong index: {path}")
        table = {r["module"]: r for r in csv.DictReader(io.StringIO(raw.decode()), delimiter="\t")}
        selected = []
        for mod, symbols in SELECT[kind].items():
            require(mod in table, f"missing {mod}")
            row = table[mod]
            key = mod.replace(".", "/")
            src = z.read(key + ".s")
            obj = z.read(key + ".o")
            require(digest(src) == row["assembly_sha256"] and
                    digest(obj) == row["object_sha256"] == row["direct_sha256"], f"bad inputs: {mod}")
            selected.append((mod, symbols, src, obj))
    return platform, selected


def link(args, tmp):
    if args.native:
        from verify_native import verify
        directory = args.native.resolve(strict=True)
        verify(directory, "linux")
        platform, sdk, mathlib = "linux", [], []
    else:
        platform, sdk = load_selected(args.sdk, "sdk")
        other, mathlib = load_selected(args.mathlib, "mathlib")
        require(platform == other, "choose archives for the same platform")
    win = platform == "windows"
    triple = TRIPLE[platform]
    tools = args.clang_dir.resolve(strict=True)
    target = args.output.resolve()
    require(target.parent == tmp.parent and not target.exists(), "choose a new output")
    require(not target.is_relative_to(tools), "keep the binary outside the tool directory")
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC") if k in os.environ}
    system = str(Path(env["SystemRoot"]) / "System32") if os.name == "nt" else os.defpath
    env.update(PATH=str(tools) + os.pathsep + system, TEMP=str(tmp), TMP=str(tmp),
               TMPDIR=str(tmp), HOME=str(tmp), LC_ALL="C")

    def run(tool, *argv):
        path = tools / (tool + (".exe" if os.name == "nt" else ""))
        result = subprocess.run([path, *argv], cwd=tmp, env=env, check=True, timeout=240,
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
        return result.stdout.decode(errors="replace")

    def assemble(src, name):
        (tmp / "input.s").write_bytes(src)
        run("clang", "-cc1as", "-triple", triple, *AS_FLAGS, "input.s", "-o", name)

    objects = ["--gc-sections", directory / "libLeanAsm.a"] if args.native else []
    for n, (mod, symbols, src, expected) in enumerate(sdk + mathlib):
        full, part = f"module-{n}.o", f"selected-{n}.o"
        assemble(src, full)
        require(normalize((tmp / full).read_bytes(), platform) == expected, f"object mismatch: {mod}")
        prefix = ".text$" if win else ".text."
        keep = ["--only-section=" + prefix + sym for sym in symbols]
        run("llvm-objcopy", "--strip-unneeded", *keep, full, part)
        table = run("llvm-nm", "--extern-only", part)
        found = set(re.findall(r"^[0-9a-fA-F]+\s+T\s+(\w+)\s*$", table, re.M))
        require(found == set(symbols) and not run("llvm-nm", "--undefined-only", part).strip(),
                f"unexpected function set or external dependencies in {mod}: {table[:700]}")
        print(mod, len(found), "verified leaf functions", flush=True)
        objects.append(part)
    harness = (b".set WIN64, 1\n" if win else b"") + (HERE / "leaf.s").read_bytes()
    assemble(harness, "driver.o")
    if win:
        kernel = (args.kernel32 or tools.parent / "lib/libkernel32.a").resolve(strict=True)
        run("ld.lld", "-m", "i386pep", "--entry=export_entry", "--subsystem=console",
            "--major-os-version=6", "--minor-os-version=1", "--major-subsystem-version=6",
            "--minor-subsystem-version=1", "--no-insert-timestamp", "--nxcompat", "--dynamicbase",
            "driver.o", *objects, kernel, "-o", "leaf.exe")
        obj = tmp / "leaf.exe"
        imports = run("llvm-readobj", "--coff-imports", obj)
        names = {s.lower() for s in re.findall(r"Name: (\S+\.dll)", imports, re.I)}
        require(names == {"kernel32.dll"}, f"unexpected imports: {names}")
    else:
        run("ld.lld", "-m", "elf_x86_64", "-static", "-z", "noexecstack", "-e", "export_entry",
            "driver.o", *objects, "-o", "leaf")
        obj = tmp / "leaf"
        require(not run("llvm-nm", "--undefined-only", obj).strip(), "unexpected Linux imports")
        symbols = set(run("llvm-nm", "--defined-only", "--just-symbol-name", obj).splitlines())
        for group in SELECT.values():
            for required in group.values():
                require(set(required) <= symbols, "missing selected function")
        require(not any("initialize_" in name for name in symbols), "unexpected initialization code")
    os.link(obj, target)
    if not win and os.name != "nt":
        target.chmod(0o755)
    print(platform, digest(obj.read_bytes()), target.name, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, help="Lean SDK export ZIP")
    parser.add_argument("--mathlib", type=Path, help="Mathlib export ZIP")
    parser.add_argument("--native", type=Path, help="verified Linux native_archive directory")
    parser.add_argument("--clang-dir", type=Path, required=True, help="Clang/LLVM bin directory with LLD")
    parser.add_argument("--kernel32", type=Path, help="MinGW libkernel32.a for Windows targets")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if (args.native and (args.sdk or args.mathlib or args.kernel32)) or (
            not args.native and not (args.sdk and args.mathlib)):
        parser.error("use --sdk and --mathlib together, or only --native for a Linux library")
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent.resolve()) as td:
        link(args, Path(td))


if __name__ == "__main__":
    main()
