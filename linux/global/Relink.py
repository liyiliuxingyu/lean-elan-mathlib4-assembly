#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reassemble six driver objects and relink the Linux executables with the pinned musl sysroot."""
import argparse
from hashlib import sha256
from pathlib import Path
import os
import subprocess

ROOT = Path(__file__).resolve().parent
TRIPLE = "x86_64-unknown-linux-musl"
DSOS = ["libstdc++.so.6.0.33", "libgcc_s.so.1", "libgmp.so.10.5.0", "libuv.so.1.0.0",
        "libssl.so.3", "libcrypto.so.3", "libicui18n.so.76.1", "libicuuc.so.76.1",
        "libicudata.so.76.1", "libz.so.1.4"]


def digest(path):
    h = sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(2**20), b""):
            h.update(b)
    return h.hexdigest()


def check(root, manifest):
    for s in manifest.read_text("utf8").splitlines():
        pin, key = s.split("  ", 1)
        path = (root/key).resolve(strict=True)
        if not path.is_relative_to(root) or digest(path) != pin:
            raise ValueError("unexpected file " + key)


def match(path, want):
    actual = digest(path)
    if actual != digest(want):
        raise ValueError("binary differs " + str(path) + " " + actual)
    print("PASS", path.name, actual, flush=True)


def relink(llvm, sysroot, out):
    check(ROOT, ROOT/"SHA256SUMS.txt")
    check(sysroot, ROOT/"checks/Sysroot.sha256")
    exe = ".exe" if os.name == "nt" else ""
    cc = llvm/("clang"+exe)
    ld = llvm/("ld.lld"+exe)
    out.mkdir(parents=True)
    lib = ROOT/"lib"
    so = sysroot/"usr/lib"
    libraries = [lib/k for k in ("libLeanAsm.a", "libLeanCoreAsm.a", "libLeanRuntimeAsm.a", "libCadicalAsm.a")]
    def run(*argv, cwd=out):
        subprocess.run(argv, cwd=cwd, check=True, stdin=subprocess.DEVNULL)
    for where, source, dest in [("rows", "Program", "Binomial"), ("probe", "Probe", "Probe"),
                                ("shift", "Program", "Translation"), ("dispatch", "Live", "Live"),
                                ("dispatch", "Table", "Table"), ("globals", "Live", "Globals")]:
        obj = out/(dest+".o")
        flags = [] if source=="Probe" else ["-target-cpu", "x86-64", "-target-feature", "+fast-15bytenop"]
        run(cc, "-cc1as", "-triple", TRIPLE, "-filetype", "obj", *flags,
            source+".s", "-o", obj, cwd=ROOT/where)
        match(obj, ROOT/where/(source+".o"))
    for name, objs in [("Binomial", [out/"Binomial.o"]), ("Mathlib", [ROOT/"everything/Everything.o"]),
                       ("Observe", [out/"Probe.o"]), ("Shift", [out/"Translation.o"]),
                       ("Dispatch", [out/"Live.o", out/"Table.o"]), ("Live", [out/"Globals.o"])]:
        run(ld, "-m", "elf_x86_64", "-pie", "--gc-sections", "--eh-frame-hdr", "--threads=3",
            "-z", "now", "-z", "relro", "-z", "noexecstack", "--dynamic-linker=/lib/ld-musl-x86_64.so.1",
            "-Map="+name+".map", "-o", name, so/"Scrt1.o", so/"crti.o", lib/"dso-handle.o", objs[0], lib/"platform.o",
            "--start-group", *objs[1:], *libraries, "--end-group", "--as-needed", *[so/k for k in DSOS],
            sysroot/"lib/ld-musl-x86_64.so.1", so/"crtn.o")
        match(out/name, ROOT/"bin"/name)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ["--llvm", "--sysroot", "--out"]:
        cli.add_argument(key, type=Path, required=True)
    args = cli.parse_args()
    relink(args.llvm.resolve(strict=True), args.sysroot.resolve(strict=True), args.out.resolve())
