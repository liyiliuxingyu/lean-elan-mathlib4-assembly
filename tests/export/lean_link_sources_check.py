#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the link-source profile, independent archive fixtures, and optional real outputs."""
import argparse
from collections import Counter
import ctypes
import json
import os
from pathlib import Path
from struct import pack
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "windows"), str(ROOT / "tools")]
import lean_rebuild as kit
from image_fixture import vector_sample
from lean_inputs import dependencies
from link_assembly import hash_path, require
from link_sources import data_text, short_import


def check_profile():
    meta = kit.profile()
    sources, objects, sizes = kit.text_inputs(meta)
    names = list(kit.link_inputs(meta))
    require(["Link/" + k for k in sorted(meta["tools"]) if k.startswith("lib/")] == names[:32]
            and [Path(k).name for k in names[:32]] == list(objects), "order of input slots")
    records = json.loads((kit.HERE / "link-sources.json").read_bytes())["inputs"]
    totals = sum((Counter(v["members"]) for v in records.values()), Counter())
    stats = json.loads(Path(__file__).with_name("LINK-CODE.json").read_bytes())
    require(totals == Counter({k: stats[k] for k in ("import", "data", "code")})
            and sum(sizes) == stats["input_bytes"] == 66062337
            and sum(v["source_bytes"] for v in records.values()) == 190049490,
            "wrong coverage or sizes")
    require(Counter(v["variant"] for v in records.values()) == {"COFF": 28, "GNU": 1, "UNIT": 3},
            "wrong library types")
    controls = kit.controls(meta, True, True)
    require(len(controls) == 120 and sources.items() <= controls.items()
            and not any(k.lower().endswith((".o", ".obj", ".a", ".dll", ".rsp")) for k in controls)
            and set(k for k in controls if k.lower().endswith(".exe")) == {"bin/lean-pack.exe"},
            "unexpected binary dependencies")
    code = kit.generate(meta, True, True)
    require("ld.lld" not in code and "dep_sources:" in code and
            "dep_results:" in code and code.count(".quad link_plans+") == 9, "input tables")
    print("32 source files, 14,001 members, 66,062,337 reconstructed bytes")
    return sources, objects


def compare(folder, root, objects):
    require({p.name for p in folder.iterdir()} == set(objects) | {"MATCH.txt"}, "output files")
    for name, expected in objects.items():
        require(hash_path(folder / name) == expected, "different output " + name)
    report = (folder / "MATCH.txt").read_bytes()
    check = "LeanAsm Windows x64 / SHA-256 MATCH\r\n" + "".join(
        h + "  " + key + "\r\n" for key, h in objects.items())
    require(report == check.encode("ascii"), "unexpected MATCH report")
    if root:
        for key, data in dependencies(root):
            require((folder / Path(key).name).read_bytes() == data, "different bytes " + key)
    print("Matched all 32 files and the generated report")


def data_object():
    return (pack("<HHIIIHH", 0x8664, 1, 0, 64, 1, 0, 0) +
            pack("<8sIIIIIIHHI", b".data", 0, 0, 4, 60, 0, 0, 0, 0, 0xc0300040) +
            b"test" + pack("<8sIhHBBI", b"example", 0, 1, 0, 2, 0, 4))


def record(label, data, text):
    return f".member {len(data):08x} {len(text):08x} {label}\n".encode("ascii") + text


def unit(data, text):
    return b".library UNIT 00000000\n" + record("test.o", data, text) + b".end\n"


def vectors():
    # Derive expected bytes independently. The same long name occurs twice.
    # COFF symbols are deduplicated; the GNU archive keeps both definitions.
    def header(name, n):
        fields = b" " * 32 if name == b"//" else (
            b"0           0     0     " + (b"0       " if name == b"/" else b"644     "))
        return name.ljust(16) + fields + str(n).encode().ljust(10) + b"\x60\n"

    def even(value, padding=b"\0"):
        return value + padding * (len(value) & 1)

    data = data_object()
    vec, src = vector_sample()
    yield unit(data, data_text(data)), data
    yield unit(vec, src), vec
    # Include all three short import kinds and an odd-sized member.
    for form in ("COFF", "GNU "):
        ms = form == "COFF"
        long = "a-long-member-name.obj"
        rows = [(long, data, data_text(data), [b"example"])] * 2
        if ms:
            for flag, label, symbols in [(4, b"Zed", [b"__imp_Zed", b"Zed"]),
                                         (5, b"Foo", [b"__imp_Foo"]),
                                         (17, b"Alias", [b"__imp_Alias"])]:
                body = label + b"\0a.dll\0" + (b"Real\0" if flag == 17 else b"")
                obj = pack("<HHHHIIHH", 0, 65535, 0, 0x8664, 0, len(body), 256, flag) + body
                rows.append(("a.dll", obj, short_import(obj), symbols))
        long_table = even(long.encode() + (b"\0" if ms else b"/\n"), b"\n")
        names = [(s, i) for i, row in enumerate(rows) for s in row[-1] if not ms or i != 1]
        pool = b"".join(s + b"\0" for s, _ in names)
        first = 4 + len(names)*4 + len(pool)
        second = 8 + len(rows)*4 + len(names)*2 + len(pool)
        prefix = 8 + 60 + first + first % 2 + 60 + len(long_table)
        if ms:
            prefix += 60 + second + second % 2
        source = f".library {form} {prefix:08x}\n".encode()
        body = b""
        offsets = []
        for key, raw, text, _ in rows:
            source += record(key, raw, text)
            offsets.append(prefix+len(body))
            body += header(b"/0" if key == long else b"a.dll/", len(raw)) + even(raw, b"\n")
        index = pack(">I", len(names)) + b"".join(pack(">I", offsets[i]) for _, i in names) + pool
        if ms:
            index = even(index)
        out = b"!<arch>\n" + header(b"/", len(index)) + even(index, b"\n")
        if ms:
            directory = pack("<I", len(rows)) + b"".join(pack("<I", o) for o in offsets)
            directory += pack("<I", len(names))
            directory += b"".join(pack("<H", i+1) for _, i in sorted(names))
            directory += b"".join(s + b"\0" for s, _ in sorted(names))
            directory = even(directory)
            out += header(b"/", len(directory)) + directory
        out += header(b"//", len(long_table)) + long_table
        yield source + b".end\n", out + body


def native_vectors(scratch):
    """Call just the assembler on synthetic data through the Windows ABI."""
    import _ctypes
    from build import coff
    require(os.name == "nt" and ctypes.sizeof(ctypes.c_void_p) == 8, "Windows x64 is required")
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        d = Path(tmp)
        wrapper = """.intel_syntax noprefix
.text
.globl start_test
start_test:
    mov eax,1
    ret
.globl test_input
test_input:
    push rdi
    push rsi
    sub rsp,8
    mov rdi,rcx
    mov rsi,rdx
    mov rdx,r8
    mov rcx,r9
    call lean_build_dependency
    add rsp,8
    pop rsi
    pop rdi
    ret
"""
        (d / "test.s").write_bytes(wrapper.encode())
        (d / "test.def").write_bytes(b"EXPORTS\ntest_input\n")
        (d / "sha.s").write_bytes(("\n".join(coff(ROOT / "mathlib4/sha256.s")) + "\n").encode())
        for target, src in [("test", "test.s"), ("sha", "sha.s"), ("input", kit.HERE / "link-inputs.s")]:
            subprocess.run(["as", "--64", "-I", ROOT, src, "-o", target+".o"], cwd=d, check=True)
        subprocess.run(["ld", "-m", "i386pep", "--shared", "-e", "start_test", "test.o",
                        "input.o", "sha.o", "test.def", "-o", "test.dll"], cwd=d, check=True)
        lib = ctypes.WinDLL(str(d / "test.dll"))
        try:
            fn = lib.test_input
            fn.restype = ctypes.c_uint64
            fn.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]

            def call(text, limit, expected=None):
                guard = b"\xa5" * 9  # also exercise unaligned output
                buf = ctypes.create_string_buffer(guard + b"\xcc" * limit + guard)
                n = fn(text, len(text), ctypes.byref(buf, len(guard)), limit)
                raw = buf.raw[:-1]
                require(raw.startswith(guard) and raw.endswith(guard), "output overrun")
                if expected is not None:
                    require(n == len(expected) and raw[9:-9] == expected, (n, text[:48]))
                else:
                    require(n == 0, "invalid input accepted")

            cases = list(vectors())
            count = 0
            for source, obj in cases:
                call(source, len(obj), obj)
                for end in range(len(source)):
                    call(source[:end], len(obj))
                call(source, len(obj)-1)
                call(source, len(obj)+1)
                call(source+b"\n", len(obj))
                count += len(source) + 3
            source, obj = cases[2]
            for old, new in [(b".member", b".badrow"), (b".library", b".invalid"),
                             (b".import", b".hexraw"), (b" 0004 ", b" 0007 "),
                             (b".data64", b".image6"), (b".hex ", b".hex\t"),
                             (b".hex ", b".hex G"), (b".end\n", b".bad\n")]:
                require(old in source, old)
                call(source.replace(old, new, 1), len(obj))
                count += 1
            raw, _ = vector_sample()
            # A raw section marked as code or executable is never data.
            for item in [raw, data_object()[:56] + pack("<I", 0x20000040) + data_object()[60:]]:
                call(unit(item, data_text(item)), len(item))
                count += 1
            for source, obj in reversed(cases):
                call(source, len(obj), obj)
            print("Native input assembler: standalone data and instructions, COFF, GNU,",
                  count, "rejections, output guards intact")
        finally:
            _ctypes.FreeLibrary(lib._handle)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sources", type=Path, help="32 generated .s files")
    p.add_argument("--inputs", type=Path, help="Run-* produced by --inputs")
    p.add_argument("--toolchain", type=Path, help="optional originals for file comparison")
    p.add_argument("--native", action="store_true", help="Windows x64 and MinGW binutils")
    p.add_argument("--scratch", type=Path, help="temporary native test parent")
    a = p.parse_args()
    if a.toolchain and not a.inputs:
        p.error("--toolchain needs --inputs")
    sources, objects = check_profile()
    if a.sources:
        for key, h in sources.items():
            require(hash_path(a.sources / Path(key).name) == h, "different source " + key)
        print("Matched 32 assembly inputs")
    if a.inputs:
        compare(a.inputs, a.toolchain, objects)
    if a.native:
        native_vectors(a.scratch)


if __name__ == "__main__":
    main()
