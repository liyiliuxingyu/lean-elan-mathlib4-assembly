#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check both native lookup ABIs against every row and rejected aliases."""

import ctypes
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
BRIDGE = """
.intel_syntax noprefix
.text
.globl probe
.type probe,@function
probe:
    push rcx
    test edx, edx
    jnz .Lpath
    call mathlib_cache_manifest_lookup_utf8@PLT
    jmp .Lsave
.Lpath:
    call mathlib_cache_manifest_lookup_path@PLT
.Lsave:
    pop r9
    mov [r9], rax
    mov [r9+8], rdx
    mov [r9+16], rcx
    mov [r9+24], r8
    ret
.section .note.GNU-stack,"",@progbits
"""
with tempfile.TemporaryDirectory() as work:
    work = Path(work)
    bridge = work / "bridge.s"
    bridge.write_text(BRIDGE)
    objects = [work / "manifest.o", work / "bridge.o"]
    for source, obj in zip([HERE / "cache_manifest.s", bridge], objects):
        subprocess.run(["as", "--64", "-o", obj, source], cwd=HERE, check=True)
    lib = work / "manifest.so"
    subprocess.run(["ld", "-shared", "-o", lib, *objects], check=True)
    probe = ctypes.CDLL(str(lib)).probe
    probe.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_int,
                      ctypes.POINTER(ctypes.c_size_t)]
    probe.restype = None

    def lookup(key, path, length=None):
        out = (ctypes.c_size_t * 4)()
        probe(key, len(key) if length is None else length, path, out)
        if out[0]:
            assert 0 < out[0] - out[3] <= len(key) + 1
            return (ctypes.string_at(out[0], 21), ctypes.string_at(out[1], 64), out[2],
                    ctypes.string_at(out[3], out[0] - out[3]))
        return None

    rows = []
    for name in ("catalog-full-corpus.tsv", "cache-dependencies.tsv"):
        rows.extend(row.split(b"\t") for row in (HERE / name).read_bytes().splitlines())
    assert len(rows) == 6641

    def verify(i):
        key, name, digest = rows[i]
        expected = name, digest, i, key + b"\t"
        path = key.replace(b".", b"/") + b".olean"
        assert lookup(key + b"extra", 0, len(key)) == expected
        assert lookup(path + b"extra", 1, len(path)) == expected

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(verify, range(len(rows))))

    for key in [b"", b"Mathlib/", b"mathlib", b"Mathlib\0", b"Mathlib.",
                b"Mathlib.olean", b"Mathlib/Algebra/AddConstMap/Basic"]:
        assert not lookup(key, 0), key
    for key in [b"", b".olean", b"Mathlib/../Mathlib.olean", b"./Mathlib.olean",
                b"/Mathlib.olean", b"Mathlib.Algebra.AddConstMap.Basic.olean",
                b"Mathlib/Algebra.AddConstMap/Basic.olean", b"Mathlib.olean.more",
                b"Mathlib//Algebra/AddConstMap/Basic.olean", b"Mathlib.OLEAN"]:
        assert not lookup(key, 1), key
    print("Native manifest lookup matched 6,641 dotted keys and 6,641 module paths")
