#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Prepare the checked reference and both module objects with the pinned Windows SDK."""
from pathlib import Path
import argparse
from hashlib import sha256
import os
import shutil
import subprocess

from check_scalar import require
from check_link import vectors

HERE = Path(__file__).resolve().parent
PIN = b"d633083e56e123dccdbeb6ca4e392fa47ad54e5a"


def prepare(a):
    work = a.out.absolute()
    work.mkdir()
    ref = work/"Reference"
    key = "Mathlib/Data/UInt."
    (ref/"Mathlib/Data").mkdir(parents=True)
    bld = a.full.resolve()/"Lean-Builder"
    sdk = bld.parent/"Lean-4.39"
    cc = bld/"llvm/bin/clang.exe"
    elf = bld.parent/"LeanELF-Windows-x64/lean-elf.exe"
    lean = sdk/"bin/lean.exe"
    tools = a.tools.resolve()
    env = dict(os.environ, HOME=str(work), TEMP=str(work), TMP=str(work), TMPDIR=str(work),
               LEAN_NUM_THREADS="1", LEAN_PATH=str(sdk/"lib/lean"), LEAN_SRC_PATH="",
               LEAN_SYSROOT=str(sdk), ELAN_HOME=str(work/"unused"),
               PATH=str(bld/"llvm/bin")+";"+str(Path(os.environ["SystemRoot"])/"System32"))

    def call(path, *cmd):
        return subprocess.run(cmd, cwd=path, env=env, stdout=subprocess.PIPE,
                              stdin=subprocess.DEVNULL, check=True).stdout
    require(call(ref, lean, "--githash").strip() == PIN, "different Lean")
    source = a.source.read_bytes()
    require(sha256(source).hexdigest() == "effe044995eb7c08e4350e8e2201e0f20f046aedd49cbbda75dae5b773d108e6",
            "source bytes differ, including line endings")
    (ref/(key+"lean")).write_bytes(source)
    for filename in ("Compile.json", "Oracle.lean"):
        (ref/filename).write_bytes((HERE/filename).read_text(encoding="utf-8").encode())
    call(ref, lean, "-j1", "--root=.", "--setup=Compile.json", "-o", key+"olean",
         "-i", key+"ilean", "-c", key+"c", key+"lean")
    for suffix in ("olean", "olean.server", "olean.private", "ilean", "ir", "ir.sig"):
        require((ref/(key+suffix)).read_bytes() == (sdk/"lib/lean"/(key+suffix)).read_bytes(), suffix)
    rows = call(ref, lean, "-j1", "--run", "Oracle.lean").replace(b"\r\n", b"\n")
    require(rows == b"".join(vectors()), "different reference")
    (ref/"Expected.txt").write_bytes(rows)
    print("PASS - measured 256 rows with the same Lean import files")
    for platform, target in [("Windows", "x86_64-w64-windows-gnu"), ("Linux", "x86_64-unknown-linux-gnu")]:
        folder = work/"Module"/platform
        folder.mkdir(parents=True)
        shutil.copyfile(ref/(key+"c"), folder/"input.c")
        opts = []
        if platform == "Linux":
            opts = ["-ffreestanding", "-fPIC", "-include", "target.h"]
            shutil.copyfile(bld.parent/"Proof-Code/target.h", folder/"target.h")
        flags = [cc, "--target="+target, "-O2", "-fno-ident", "-ffunction-sections",
                 "-fdata-sections", *opts, "-I", bld/"include", "-ffile-prefix-map="+str(bld)+"=LeanSDK"]
        call(folder, *flags, "-c", "input.c", "-o", "Direct.o")
        call(folder, *flags, "-S", "-masm=intel", "input.c", "-o", "Clang.s")
        call(folder, cc, "-cc1as", "-triple", target, "-filetype", "obj", "-target-cpu", "x86-64",
             "-target-feature", "+fast-15bytenop", "Clang.s", "-o", "Clang.o")
        if platform == "Windows":
            call(folder, tools/"lean-object.exe", "Direct.o", "Code.s")
            call(folder, tools/"lean-object.exe", "--listing", "Direct.o", "Listing.txt")
            call(folder, tools/"lean-assemble.exe", "Code.s", "Again.o")
        else:
            call(folder, elf, "--recover", "Direct.o", "Code.s")
            call(folder, elf, "--listing", "Direct.o", "Listing.txt")
            call(folder, elf, "Code.s", "Again.o")
        refobj = bld.parent/"Mathlib.Data.UInt"/platform/"Module.o"
        raw = (folder/"Direct.o").read_bytes()
        require(raw == refobj.read_bytes() == (folder/"Again.o").read_bytes() == (folder/"Clang.o").read_bytes(),
                platform)
        print(platform, len(raw), sha256(raw).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("full", "tools", "source", "out"):
        parser.add_argument("--"+flag, required=True, type=Path)
    prepare(parser.parse_args())
