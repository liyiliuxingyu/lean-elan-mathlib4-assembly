#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check self-contained emission and the external ABI of the remaining four functions."""
import argparse
import os
from pathlib import Path
import subprocess

from check_library import require, digest

HERE = Path(__file__).resolve().parent/"extern"
SELECTION = (
    ("Root", "Cache.IO",
     "lp_mathlib_Cache_IO_isMathlibRoot",
     "32a15d50be8097556fd4849c3387aa52a8e007d4d6b04d01514018b615fc8d10"),
    ("Empty", "Mathlib.CategoryTheory.PEmpty",
     "lp_mathlib_CategoryTheory_functorOfIsEmpty___at___00CategoryTheory_equivalenceOfIsEmpty___at___00CategoryTheory_emptyEquivalence_spec__0_spec__0___redArg___lam__0",
     "c00d9ce0fb7038db4ed49569546b946d8b50723d0d757c93bb3bbe9bd8b80a80"),
    ("Semigroup", "Mathlib.Algebra.Group.Semigroup",
     "lp_mathlib_instSemigroupPEmpty___lam__0",
     "66b7b90913a0bb4d65d9d388d484225e14093e4710e39345b63d1d650db94f84"),
    ("Fin", "Batteries.Data.Fin.Coding",
     "lp_batteries_Fin_decodeEmpty___redArg",
     "25029fa75d178dbb55a1e4538fffa504503e750afd97ab0a579f8ff59c1f4e30"),
)
ROOT = "lp_mathlib_Cache_IO_isPartOfMathlibCache___closed__0"


def run(cwd, *args, rc=0, env=None):
    r = subprocess.run(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=180)
    require(r.returncode == rc, args, rc, r.returncode, r.stderr[:260], r.stdout[:80])
    if rc in (2, 3, 4, 5):
        require(r.stderr and not r.stdout, args)
    return r.stdout


def sources(roots):
    data = []
    for _, mod, _, pin in SELECTION:
        candidates = [root/(mod.replace(".", "/")+".c") for root in roots]
        found = [p.read_bytes().replace(b"\r\n", b"\n") for p in candidates if p.is_file()]
        require(found and all(digest(v) == pin for v in found), mod)
        data.append(found[0])
    return data


def reference(inputs):
    # Copy only the exact generated function bodies and two constants.
    # The runtime library provides the path lookup and panic functions.
    out = b"#include <lean/lean.h>\nuint8_t l_System_FilePath_pathExists(lean_object*);\n"
    for line in inputs[0].splitlines(keepends=True):
        if line.startswith(b"static const ") and b" "+ROOT.encode() in line:
            out += line
    require(out.count(b"static const ") == 2, "constant strings")
    for data, (_, _, name, _) in zip(inputs, SELECTION):
        first = data.index(b"LEAN_EXPORT uint8_t "+name.encode()+b"(")
        start = data.index(b"LEAN_EXPORT uint8_t "+name.encode()+b"(", first+1)
        out += data[start:data.index(b"\n}\n}\n", start)+5]
    require(out.count(b"lean_internal_panic_unreachable();") == 3 and
            out.count(b"l_System_FilePath_pathExists(") == 2, "external calls")
    return out


def change(src, value):
    require(len(value) == 7 and src.count(b'.m_data = "Mathlib"') == 1, value)
    return src.replace(b'.m_data = "Mathlib"', b'.m_data = "'+value+b'"')


def compile_inputs(d, tool, inputs, a):
    out = []
    win = os.name == "nt"
    for key in ("coff", "elf"):
        side = d/key
        side.mkdir()
        local = win == (key == "coff")
        for i, ((stem, _, name, _), source) in enumerate(zip(SELECTION, inputs)):
            c, obj, asm = (side/(stem+e) for e in (".c", ".o", ".s"))
            c.write_bytes(source)
            asm.write_bytes(run(side, tool, "--asm-"+key, name, c))
            require(not run(side, tool, "--"+key, name, c, obj), name)
            require(obj.is_file() and obj.stat().st_size > 300, obj)
            require(not run(side, tool, "--recover", obj, stem+".rec.s"), name)
            require(asm.read_bytes() == (side/(stem+".rec.s")).read_bytes(), name)
            run(side, tool, "--assemble", asm, stem+".again.o")
            require(obj.read_bytes() == (side/(stem+".again.o")).read_bytes(), name)
            if local:
                require(run(side, tool, "--asm", name, c) == asm.read_bytes(), name)
                run(side, tool, "--object", name, c, stem+".local.o")
                require(obj.read_bytes() == (side/(stem+".local.o")).read_bytes(), name)
                run(side, a.assembler, "--64", asm, "-o", stem+".gnu.o")
                require(obj.read_bytes() == (side/(stem+".gnu.o")).read_bytes(),
                        "GNU as differs. Use the pinned assembler profile.", name)
                out.append(obj)
            if i == 0:
                offset = obj.read_bytes().index(b"App_123" if b' = "App_123"' in source else b"Mathlib")
                require(obj.read_bytes()[offset-32:offset] == bytes(7)+bytes([249])+
                        b"".join(x.to_bytes(8, "little") for x in (8, 8, 7)), "string header")
    require(len(out) == 4, "native set")
    (d/"Reference.c").write_bytes(reference(inputs))
    print("PASS - 8 object round trips and 4 GNU assembler comparisons", flush=True)
    return out


def negatives(a, inputs):
    d = a.out/"Rejected"
    d.mkdir()
    tool = a.tool
    n = words = 0
    for i, (text, (stem, _, name, _)) in enumerate(zip(inputs, SELECTION)):
        src = d/(stem+".c")
        expected = (a.out/"Original/coff"/(stem+".s")).read_bytes()
        for other in (text, b"\xef\xbb\xbf"+text, text.replace(b"\n", b"\r\n")):
            src.write_bytes(other)
            require(run(d, tool, "--asm-coff", name, src) == expected, name)
        for sym in (name+"___boxed", name[:-1], "not_an_export", "A"*255):
            run(d, tool, "--asm", sym, src, rc=4)
        run(d, tool, "--asm", "A"*256, src, rc=2)
        run(d, tool, "--program", name, src, "Partial", rc=2)
        wrong = [b"", text[:-1], text+b"\n", b"\xef\xbb\xbf\xef\xbb\xbf"+text,
                 b"\r"+text[1:], text[:7]+b"\0"+text[8:], inputs[(i+1)%4],
                 text.replace(b"LEAN_EXPORT", b"LEAN_EXpORT", 1),
                 text.replace(b"panic_unreachable();" if i else b"l_System_FilePath_pathExists(",
                              b"panic_unreachablE();" if i else b"l_System_FilePath_pathExistS(")]
        if i == 0:
            wrong.extend(change(text, bytes([ch])+b"athlib") for ch in
                         (0, 10, 13, 32, 34, 46, 47, 58, 63, 64, 91, 92, 96, 123, 127, 128, 255))
        for other in wrong:
            require(other != text, name)
            src.write_bytes(other)
            for key in ("coff", "elf"):
                run(d, tool, "--asm-"+key, name, src, rc=4)
                run(d, tool, "--"+key, name, src, "Partial", rc=4)
                require(not (d/"Partial").exists(), name)
            n += 1
        for key in ("coff", "elf"):
            for fmt, flag in (("o", "--recover"), ("s", "--assemble")):
                raw = (a.out/"Original"/key/(stem+"."+fmt)).read_bytes()
                test = d/"Changed"
                # A high-bit change can never be a permitted path edit.
                indices = range(len(raw)) if a.exhaustive else sorted(
                    {0, 2, len(raw)//3, len(raw)//2, len(raw)-1})
                for j in indices:
                    test.write_bytes(raw[:j]+bytes([raw[j]^128])+raw[j+1:])
                    run(d, tool, flag, test, "Partial", rc=4)
                    require(not (d/"Partial").exists(), "changed input")
                    words += 1
                for x in (raw+b"\0", raw[:-1]):
                    test.write_bytes(x)
                    run(d, tool, flag, test, "Partial", rc=4)
                    words += 1
                path = a.out/"Original"/key/(stem+"."+fmt)
                run(d, tool, flag, path, path, rc=3)
                require(path.read_bytes() == raw, path)
    src.write_bytes(b"0"*(1024*1024+1))
    run(d, tool, "--asm", name, src, rc=5)
    run(d, tool, "--asm", name, "Missing.c", rc=3)
    keep = d/"Keep"
    keep.write_bytes(b"old")
    for flag in ("--object", "--coff", "--elf"):
        run(d, tool, flag, name, a.out/"Original/coff/Fin.c", keep, rc=3)
        require(keep.read_bytes() == b"old", "overwritten")
    print("PASS -", n, "invalid C inputs per target and mode,", words,
          "bad objects and assemblies, unsupported programs, bounds and no overwrite", flush=True)


def paths(d, selected):
    for tag, path in (("Absent", ""), ("Directory", selected), ("File", selected),
                      ("Other", selected+"2"), ("Changed", "Mathlib" if selected != "Mathlib" else "App_123")):
        base = d/tag
        base.mkdir()
        if tag == "File":
            (base/path).write_bytes(b"x")
        elif path:
            (base/path).mkdir()
        yield base, 1 if tag in ("Directory", "File") else 0
    if os.name != "nt":
        for tag, target in (("Symlink", "File"), ("Dangling", "Absent")):
            base = d/tag
            base.mkdir()
            (base/selected).symlink_to(d/target/selected)
            yield base, int(tag == "Symlink")


def check_host(d, cases, exe, env=None, probe=True):
    for base, expected in cases:
        require(run(base, exe, env=env).replace(b"\r\n", b"\n") == f"{expected}\n".encode(), exe, base)
    if probe:
        for k in (1, 2, 3):
            require(not run(d, exe, str(k), rc=90+k), exe, k)
        for arg in ("4", "11", "", "bad"):
            p = subprocess.run([exe, arg], cwd=d, capture_output=True, timeout=60)
            require(p.returncode == 2 and not p.stdout, exe, arg)


def link_windows(a, d, objects, cases):
    import sys
    sys.path.insert(0, str(HERE.parents[3]/"windows"))
    from build_c_extern import gnu_link
    driver = d/"Host.o"
    run(d, a.assembler, "--64", "--defsym", "WIN64=1", HERE/"Host.s", "-o", driver)
    expected = d/"Expected.exe"
    gnu_link(d, a.prefix, expected, driver, *objects)
    exe = d/"RootProbe.exe"
    run(d, a.linker, "--expect", digest(expected.read_bytes()), "win_start", exe, driver, *objects)
    require(exe.read_bytes() == expected.read_bytes(), "linker divergence")
    check_host(d, cases, exe)
    print("PASS - Windows path checks, 3 nonreturning probes and full PE comparison", flush=True)
    if a.sdk:
        run(d, a.cc, "-O2", "-fno-ident", "-I", a.sdk/"include", "-c", "Reference.c", "-o", "Reference.o")
        run(d, a.cc, "-O2", "-fno-ident", "-c", HERE/"Runtime.c", "-o", "Runtime.o")
        env = dict(os.environ)
        env["PATH"] = str(a.sdk/"bin")+os.pathsep+env.get("PATH", "")
        for outputs, exe in [(["Reference.o"], "Original.exe"), (objects, "Emitted.exe")]:
            run(d, a.cc, "Runtime.o", *outputs, "-L", a.sdk/"lib/lean", "-lInit_shared",
                "-lleanshared", "-lleanshared_1", "-lleanshared_2", "-lleanshared_3", "-o", exe)
            # The official panic targets are linked but intentionally never called.
            check_host(d, cases, d/exe, env=env, probe=False)
        print("PASS - both path implementations linked to the Windows Lean runtime", flush=True)


def link_linux(a, d, objects, cases):
    run(d, a.assembler, "--64", HERE/"Host.s", "-o", "Host.o")
    run(d, a.ld, "-m", "elf_x86_64", "-static", "-s", "--build-id=none", "-e", "_start",
        "Host.o", *objects, "-o", "RootProbe")
    check_host(d, cases, d/"RootProbe")
    print("PASS - Linux files, directories, symlinks, and 3 nonreturning probes", flush=True)


def main(a):
    a.out = a.out.resolve()
    a.tool = a.tool.resolve(strict=True)
    if a.linker:
        a.linker = a.linker.resolve(strict=True)
    if a.sdk:
        a.sdk = a.sdk.resolve(strict=True)
    originals = sources(a.ir)
    a.out.mkdir()
    for tag, key in (("Original", "Mathlib"), ("Edited", "App_123")):
        d = a.out/tag
        d.mkdir()
        inputs = [change(originals[0], key.encode()), *originals[1:]]
        objects = compile_inputs(d, a.tool, inputs, a)
        cases = list(paths(d, key))
        if os.name == "nt":
            require(a.linker, "supply --linker on Windows")
            link_windows(a, d, objects, cases)
        else:
            link_linux(a, d, objects, cases)
    negatives(a, originals)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tool", type=Path)
    p.add_argument("--linker", type=Path)
    p.add_argument("--ir", type=Path, action="append", required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--exhaustive", action="store_true", help="flip the high bit at every byte in each original artifact")
    p.add_argument("--windows-sdk", dest="sdk", type=Path)
    p.add_argument("--cc", default="clang")
    p.add_argument("--prefix", default="")
    p.add_argument("--as", dest="assembler", default="as")
    p.add_argument("--ld", default="ld")
    main(p.parse_args())
