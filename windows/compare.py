#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Optional differential check against a copied Lean + Clang Windows toolchain."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

from check import check, programs, vectors, ROOT


def compare(out, tc, clang, work, mathlib=None):
    tc, clang, work = tc.resolve(), clang.resolve(), work.resolve()
    trees = [tc, clang] + ([mathlib.resolve()] if mathlib else [])
    if any(p in work.parents or p == work for p in trees):
        raise ValueError("Select a working directory separate from the toolchains and Mathlib")
    work.mkdir(exist_ok=True, parents=True)
    env = os.environ.copy()
    env.update(LEAN_SYSROOT=str(tc), LEAN_PATH=str(tc / "lib/lean"),
               LEAN_CC=str(clang / "bin/clang.exe"), TEMP=str(work), TMP=str(work),
               HOME=str(work), ELAN_HOME=str(work/"home"),
               PATH=os.pathsep.join([str(tc / "bin"), str(clang / "bin"), os.environ["SystemRoot"] + r"\System32"]))
    lean, cc = tc / "bin/lean.exe", clang / "bin/clang.exe"
    objdump = clang / "bin/llvm-objdump.exe"

    def execute(*cmd, data=None):
        return subprocess.run([str(x) for x in cmd], cwd=work, env=env, input=data,
                              check=True, stdout=subprocess.PIPE, timeout=240).stdout

    def emit(stem):
        messages = execute(lean, "-j1", "-c", stem + ".c", "-o", stem + ".olean", stem + ".lean")
        # The copied toolchain can contain absolute build paths in leanc.
        # Feed the copied headers and library directory to Clang directly.
        flags = ("-I", tc / "include", f"-ffile-prefix-map={tc}=LeanSDK",
                 "-O2", "-ffunction-sections", "-fdata-sections")
        execute(cc, *flags, "-S", "-masm=intel", stem + ".c", "-o", stem + ".s")
        execute(cc, *flags, "-c", stem + ".c", "-o", stem + ".o")
        execute(cc, "-c", stem + ".s", "-o", stem + ".from-s.o")
        for route in ("", ".from-s"):
            listing = execute(objdump, "-dr", "--x86-asm-syntax=intel", stem + route + ".o")
            (work / (stem + route + ".disasm.txt")).write_bytes(listing)
        return messages

    def link(obj, output):
        libs = [p for p in (tc / "lib/lean").glob("lib*.dll.a")
                if p.name.lower().startswith(("libinit_shared", "libleanshared"))]
        execute(cc, "-fuse-ld=lld", obj, *libs, "-o", output)

    version = execute(lean, "--version").decode().strip()
    print(version, flush=True)
    mix = (ROOT / "windows/examples/Mix.lean").read_bytes()
    (work / "Mix.lean").write_bytes(mix)
    emit("Mix")
    asm = execute(out / "bin/lean.exe", "--compile-u64", "-", data=mix)
    (work / "Direct.s").write_bytes(asm)
    execute(cc, "-c", "Direct.s", "-o", "Direct.from-s.o")
    execute(out / "bin/lean.exe", "--compile-u64-o", "Mix.lean", "Direct.o")
    for obj in ("Direct", "Direct.from-s"):
        (work / (obj + ".disasm.txt")).write_bytes(execute(objdump, "-dr", "--x86-asm-syntax=intel", obj+".o"))
    # Build, link and actually execute both implementations with the same inputs.
    (work / "Call.c").write_bytes(b"""#include <stdint.h>
#include <stdio.h>
uint64_t l_mix(uint64_t, uint64_t);
uint64_t lean_u64_eval(uint64_t, uint64_t);
int main(void) {
    uint64_t x = l_mix(7, 2), y = lean_u64_eval(7, 2);
    printf("Lean C = %llu, direct = %llu\\n", (unsigned long long)x, (unsigned long long)y);
    return !(x == 22 && y == x);
}
""")
    execute(cc, "-c", "-O2", "Call.c", "-o", "Call.o")
    for direct in ("Direct.o", "Direct.from-s.o"):
        for name in ("Mix.o", "Mix.from-s.o"):
            libs = sorted((tc / "lib/lean").glob("lib*shared*.dll.a"))
            execute(cc, "-fuse-ld=lld", "Call.o", direct, name, *libs, "-o", "Call.exe")
            print(direct, name, execute(work / "Call.exe").decode().strip(), flush=True)

    # Let Lean initialize constants and its own runtime as usual. One program
    # runs the 42 definitions, and each definition consumes its declared arity.
    cases = list(programs())
    lines = ["set_option linter.unusedVariables false", "set_option maxRecDepth 4096"]
    lines.extend(code.decode("utf-8") for _, _, code, _, _ in cases)
    lines.append("def winRun (a b c d e f : UInt64) : IO Unit := do")
    for name, arity, *_ in cases:
        args = " ".join("abcdef"[:arity])
        lines.append(f"  IO.println ({name} {args})")
    lines.append("def main : IO Unit := do")
    for row in vectors():
        lines.append("  winRun " + " ".join(map(str, row)))
    (work / "Reference.lean").write_bytes(("\n".join(lines) + "\n").encode())
    emit("Reference")
    records = []
    for obj in ("Reference.o", "Reference.from-s.o"):
        link(obj, "Reference.exe")
        rows = execute(work / "Reference.exe").decode().splitlines()
        check(len(rows) == len(cases) * 64, len(rows))
        for i, (name, _, _, _, expected) in enumerate(cases):
            values = rows[i::len(cases)]
            digest = hashlib.sha256(("\n".join(values) + "\n").encode("ascii")).hexdigest()
            check(digest == expected, obj, name, digest, expected)
            records.append(f"{obj}\t{name}\t{len(values)}\t{digest}")
        print(obj, len(rows), "values matched all pinned digests", flush=True)
    (work / "summary.tsv").write_bytes(("object\tfunction\tcases\tsha256\n" + "\n".join(records) + "\n").encode())
    if mathlib:
        ml = mathlib.resolve()
        paths = [ml / ".lake/build/lib/lean"]
        paths += sorted((ml / ".lake/packages").glob("*/.lake/build/lib/lean"))
        if not (paths[0] / "Mathlib.olean").is_file():
            raise FileNotFoundError("Expected a copied Mathlib build with Mathlib.olean")
        env["LEAN_PATH"] = os.pathsep.join([str(p) for p in paths] + [str(tc / "lib/lean")])
        (work / "Full.lean").write_bytes((ROOT / "windows/examples/Full.lean").read_bytes())
        messages = emit("Full")
        check(messages.strip() == b"8", messages)
        print("Full.lean: import Mathlib, Nat.succ_injective, ring, #eval wordDistance 3 11 = 8", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "build/windows")
    parser.add_argument("--toolchain", type=Path, required=True, help="Lean root with bin/lean.exe")
    parser.add_argument("--clang", type=Path, required=True, help="Clang root with bin/clang.exe")
    parser.add_argument("--work", type=Path, help="Empty directory for retaining the two builds")
    parser.add_argument("--mathlib", type=Path, help="Optional copied Mathlib root containing .lake/build")
    options = parser.parse_args()
    if options.work:
        if options.work.exists() and any(options.work.iterdir()):
            parser.error("--work must be empty")
        compare(options.out.resolve(), options.toolchain, options.clang, options.work, options.mathlib)
    else:
        with tempfile.TemporaryDirectory(dir=options.out) as directory:
            compare(options.out.resolve(), options.toolchain, options.clang, Path(directory), options.mathlib)
