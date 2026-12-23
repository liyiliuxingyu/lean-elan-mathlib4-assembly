#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reassemble MinGW dependency objects and recover their exact rlib member locations."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from assembly_export import canonical, digest, normalize, require
from rebuild_sdk import wait_memory


def native_coff(data):
    # MinGW's -Wa,-mbig-obj uses the anonymous bigobj header. Preserve all
    # bytes in that case, including its reproducible zero timestamp.
    if data[:8] == bytes.fromhex("0000ffff02006486"):
        require(len(data) >= 56 and data[12:28] == bytes.fromhex("c7a1bad1eebaa94baf20faf66aa4dcb8"),
                "invalid AMD64 bigobj header")
        return data
    return normalize(data, "windows")


def members(raw):
    """Iterate embedded GNU ar objects, including names in the long-name table."""
    require(raw[:8] == b"!<arch>\n", "expected embedded ar archive")
    pos, names = 8, b""
    while pos < len(raw):
        head = raw[pos:pos+60]
        require(len(head) == 60 and head[58:] == b"\x60\n" and head[48:58].strip().isdigit(),
                "invalid ar header")
        pos += len(head)
        length, field = int(head[48:58]), head[:16].strip()
        require(pos + length <= len(raw), "truncated ar member")
        data = raw[pos:pos+length]
        if field == b"//":
            names = data
        elif field.startswith(b"/") and field[1:].isdigit():
            offset = int(field[1:])
            require(0 <= offset < len(names), "name outside ar table")
            field, sep, _ = names[offset:].partition(b"/\n")
            require(sep and field, "unterminated long member name")
        elif field not in (b"/", b"/SYM64/"):
            field = field.removesuffix(b"/")
        yield field.decode("utf-8"), pos, data
        pos += length
        if length % 2:
            require(raw[pos:pos+1] == b"\n", "incorrect ar alignment")
            pos += 1


def collect(folder):
    result = {}
    for label in sorted(folder.glob("*/source")):
        src = label.parent
        require(src.resolve().is_relative_to(folder), "external capture")
        before = (src / "direct.o").read_bytes()
        key = digest(native_coff(before))
        result.setdefault(key, []).append(src)
    require(result, "no captured native objects")
    return result


def build(src, stamp, out, gcc, llvm, reserve):
    """Use only the GCC output as assembler input. Never copy instructions from the object."""
    asm = (src / "module.s").read_bytes()
    obj = (src / "direct.o").read_bytes()
    expected = native_coff(obj)
    require(digest(expected) == stamp, "modified reference object")
    flags = (src / "flags").read_text(encoding="utf-8").splitlines()
    require(all(k in ("-Wa,-mbig-obj", "-Wa,--noexecstack") for k in flags),
            "unrecognized assembler flags " + repr(flags))
    label = (src / "source").read_text(encoding="utf-8").replace("\\", "/").split("/")[-1]
    if out.exists():
        info = json.loads((out / "UNIT.json").read_bytes())
        require(info["normalized"] == stamp and info["flags"] == flags and
                info["assembly"] == digest(asm) == digest((out / "module.s").read_bytes()) and
                info["listing"] == digest((out / "module.disasm.txt").read_bytes()) and
                info["object"] == digest((out / "module.o").read_bytes()) and
                native_coff((out / "module.o").read_bytes()) == expected, "changed native cache")
        return info
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder = Path(tmp) / "c"
        folder.mkdir()
        env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC") if k in os.environ}
        env.update(PATH=os.pathsep.join(map(str, [gcc, llvm, Path(env["SystemRoot"]) / "System32"])),
                   TEMP=tmp, TMP=tmp, TMPDIR=tmp, HOME=tmp, USERPROFILE=tmp)

        def call(*args):
            wait_memory(reserve)
            result = subprocess.run(args, cwd=folder, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                                    timeout=900, creationflags=subprocess.CREATE_NO_WINDOW)
            require(result.returncode == 0, f"{label}: {result.returncode} {result.stderr[:400]!r}")
            return result.stdout

        (folder / "module.s").write_bytes(asm)
        call(gcc / "gcc.exe", "-m64", *flags, "-c", "-x", "assembler", "module.s", "-o", "module.o")
        new = (folder / "module.o").read_bytes()
        require(native_coff(new) == expected, "native object differs: " + label + " " + stamp)
        listing = call(llvm / "llvm-objdump.exe", "-dr", "--x86-asm-syntax=intel", "module.o")
        (folder / "module.disasm.txt").write_bytes(listing)
        info = dict(kind="native", source=label, flags=flags, assembly=digest(asm),
                    assembly_bytes=len(asm), object=digest(new), object_bytes=len(new),
                    normalized=stamp, direct=digest(obj), listing=digest(listing))
        (folder / "UNIT.json").write_bytes(canonical(info))
        folder.rename(out)
        return info


def replace(raw, rust_pos, context):
    """Replace the native members, preserving the layout used by the linker's index."""
    result, stubs, items = bytearray(raw), [], []
    for name, offset, body in members(raw):
        if offset == rust_pos or name in ("/", "//", "/SYM64/", "lib.rmeta", "lib.rmeta-link"):
            continue
        if re.search(r"\.dll(?:[th]|s[0-9]+)\.o$", name, re.I):
            stubs.append(name)
            continue
        require(name.endswith((".o", ".obj")), "unrecognized library input: " + name)
        stamp = digest(native_coff(body))
        if context is not None:
            captures, cache, gcc, llvm, reserve, used = context
            require(stamp in captures, "no assembly source for " + name + " " + stamp)
            folder = cache / stamp
            if stamp not in used:
                used[stamp] = build(captures[stamp][0], stamp, folder, gcc, llvm, reserve)
            obj = (folder / "module.o").read_bytes()
            require(native_coff(obj) == native_coff(body), "different object: " + name)
            result[offset:offset + len(body)] = obj
        items.append(dict(name=name, offset=offset, normalized=stamp))
    require(len(result) == len(raw), "archive length changed")
    return bytes(result), items, stubs


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for field in ("captures", "cache", "mingw", "llvm"):
        p.add_argument("--" + field, type=Path, required=True)
    p.add_argument("--reserve-mib", type=int, default=4096)
    a = p.parse_args()
    sources = a.captures.resolve(strict=True)
    cache = a.cache.resolve()
    require(os.name == "nt" and 0 <= a.reserve_mib <= 1048576 and not cache.is_relative_to(sources),
            "invalid Windows export options")
    records = collect(sources)
    print("Checking", len(records), "captured objects", flush=True)
    for idx, (checksum, choices) in enumerate(records.items(), 1):
        build(choices[0], checksum, cache / checksum, a.mingw.resolve(strict=True),
              a.llvm.resolve(strict=True), a.reserve_mib)
        if idx % 50 == 0:
            print("Verified", idx, flush=True)
    print("Cache ready for", len(records), "distinct native inputs")
