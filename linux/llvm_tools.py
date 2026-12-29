#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the three static Linux ELF tools with LLVM and optionally test them on Linux."""
import argparse
from hashlib import sha256
from pathlib import Path
import platform
import struct
import subprocess
import sys


ROOT = Path(__file__).resolve().parent.parent
TOOLS = ("lean-object", "lean-assemble", "lean-pack")
TRIPLE = "x86_64-unknown-linux-gnu"


def digest(path, kind):
    b = path.read_bytes()
    if len(b) < 64 or b[:7] != b"\x7fELF\x02\x01\x01" or struct.unpack_from("<HH", b, 16) != (kind, 62):
        raise ValueError(("expected x86-64 ELF", kind, path))
    if kind == 2:
        entry, start = struct.unpack_from("<QQ", b, 24)
        stride, count = struct.unpack_from("<HH", b, 54)
        if not entry or stride != 56 or start + stride * count > len(b):
            raise ValueError(("bad program headers", path))
        found = False
        for i in range(count):
            tag, flags, offset, address, _, size = struct.unpack_from("<IIQQQQ", b, start + stride * i)
            if tag in (2, 3):
                raise ValueError(("dynamic section or interpreter", path))
            if tag == 1 and flags & 1 and address <= entry < address + size and offset + size <= len(b):
                found = True
        if not found:
            raise ValueError(("entry outside executable segment", path))
    return sha256(b).hexdigest()


def build(out, clang, linker):
    out.mkdir(parents=True, exist_ok=False)
    objects = out / "obj"
    objects.mkdir()
    for name in ("sha256", *TOOLS):
        source = ROOT / ("mathlib4" if name == "sha256" else "linux") / (name + ".s")
        obj = objects / (name + ".o")
        subprocess.run([clang, "-cc1as", "-triple", TRIPLE, "-filetype", "obj", "-I", ROOT,
                        "-o", obj, source], check=True)
        print(digest(obj, 1), obj.name, flush=True)
    lines = []
    for name in TOOLS:
        path = out / name
        subprocess.run([linker, "-flavor", "gnu", "-m", "elf_x86_64", "-static", "-e", "_start",
                        "--build-id=none", "-o", path, objects / (name + ".o"), objects / "sha256.o"],
                       check=True)
        line = digest(path, 2) + "  " + name + "\n"
        lines.append(line)
        print(line, end="", flush=True)
    with (out / "SHA256SUMS.txt").open("xb") as f:
        f.write("".join(lines).encode("ascii"))


def check(folder):
    files = [folder / name for name in TOOLS]
    expected = "".join(digest(p, 2) + "  " + p.name + "\n" for p in files)
    if (folder / "SHA256SUMS.txt").read_bytes() != expected.encode("ascii"):
        raise ValueError("incorrect ELF tool checksums")
    for exe in files:
        data = subprocess.check_output([exe, "--help"], stdin=subprocess.DEVNULL, timeout=30)
        if b"Usage: " + exe.name.encode("ascii") not in data:
            raise ValueError(("missing help", exe))
    reader, writer, pack = files
    for test, paths in (("linux_object_check", [reader]), ("linux_assembler_check", [writer, reader]),
                        ("elf_listing_check", [reader, writer]), ("image_check", [reader, writer]),
                        ("pack_check", [pack])):
        script = ROOT / "tests/export" / (test + ".py")
        subprocess.run([sys.executable, "-B", script, *paths], check=True, cwd=ROOT)
    print("PASS - three static Linux x64 commands and five suites", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    action = p.add_mutually_exclusive_group(required=True)
    action.add_argument("--out", type=Path, help="new build directory")
    action.add_argument("--check", type=Path, help="run a trusted build on Linux x86-64")
    p.add_argument("--clang", default="clang")
    p.add_argument("--lld", default="ld.lld")
    a = p.parse_args()
    if a.out:
        build(a.out.absolute(), a.clang, a.lld)
    else:
        if sys.platform != "linux" or platform.machine() != "x86_64":
            p.error("--check requires Linux x86-64")
        check(a.check.resolve(strict=True))


if __name__ == "__main__":
    main()
