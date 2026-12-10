#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise direct import enumeration with small, hand-encoded cache modules."""

import ctypes
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

bin_dir = Path(sys.argv[1]).resolve()


def cached_imports(path, entries):
    # LGZ2, ordinary constructor encoding. Import contains a Name and one
    # scalar word whose lowest byte is runtimeOnly. An empty Name is boxed 0.
    imports = bytearray((0, 0xd0 + len(entries)))
    for parts, flag in entries:
        name = b"\xd0"
        for part in parts:
            # Name.str stores prefix, string, cached hash.
            name = b"\x15" + name + b"\x30" + part + b"\0" + bytes(8)
        imports.extend(b"\x03" + name + struct.pack("<Q", flag))
    header = b"LGZ2" + struct.pack("<IQ", 0x12345678, 0)
    header += b"6caaee842e9495688c1567e78c0e68dbb96942aa" + bytes((1, 4, 19, 0, 255))
    module = header + b"\x0a" + imports + b"\x00\xd0" * 4
    # Single-segment Zstandard frame, one uncompressed final block.
    frame = b"\x28\xb5\x2f\xfd\xa0" + struct.pack("<I", len(module))
    frame += (len(module) << 3 | 1).to_bytes(3, "little") + module
    path.write_bytes(b"LTR2" + bytes(8) + b"mod.olean\0\x01" +
                     struct.pack("<Q", len(frame)) + frame)


def run(reader, *args, status=0, out=None):
    command = [reader, *args]
    result = subprocess.run(command, stdout=out if out is not None else subprocess.PIPE,
                            stderr=subprocess.PIPE)
    assert result.returncode == status, (command, result.returncode, result.stderr)
    assert bool(result.stderr) == (status != 0), (command, result.stderr)
    return result.stdout


def check_reentrant_visit(raw):
    pointer = ctypes.c_void_p
    size = ctypes.c_size_t
    callback = ctypes.CFUNCTYPE(ctypes.c_int, pointer, pointer, size)
    probe = ctypes.CDLL(str(bin_dir / "cache-import-visit-test.so")).mathlib_cache_visit_imports
    probe.argtypes = [pointer, size, callback, pointer]
    probe.restype = ctypes.c_int
    data = raw.read_bytes()
    visits = []
    nested_status = []

    @callback
    def nested(context, path, length):
        visits.append((context, ctypes.string_at(path, length)))
        return int(len(visits) == 3)   # fail on the second nested edge

    @callback
    def outer(context, path, length):
        value = ctypes.string_at(path, length)
        visits.append((context, value))
        if len(visits) == 1:
            nested_status.append(probe(data, len(data), nested, 2))
            visits.append((context, ctypes.string_at(path, length)))
        return 0

    assert probe(data, len(data), outer, 1) == 0 and nested_status == [-2]
    first = b"Foo/a.b.olean"
    second = "运行/Extra.olean".encode()
    assert visits == [(1, first), (2, first), (2, second), (1, first), (1, second), (1, first)]
    assert probe(b"!", 1, outer, 1) == -1
    assert probe(None, len(data), outer, 1) == -1
    assert probe(data, len(data), callback(), 1) == -1
    assert len(visits) == 6


with TemporaryDirectory() as temp:
    root = Path(temp)
    regular = ([b"Foo", b"a.b"], 0)
    runtime = (["运行".encode(), b"Extra"], 1)
    first_row = b"import\tFoo/a.b.olean\n"
    runtime_row = "runtime-only\t运行/Extra.olean\n".encode()
    boundary = b"x" * 4089       # path incl ".olean" is 4095 bytes plus NUL
    cases = [
        ([], b"", 0),
        ([regular, runtime, regular], first_row + runtime_row + first_row, 0),
        ([([boundary], 1)], b"runtime-only\t" + boundary + b".olean\n", 0),
        ([regular, ([boundary + b"x"], 1)], first_row, 2),
        ([regular, ([], 1)], first_row, 2),
        ([regular, ([b""], 0)], first_row, 2),
        ([regular, ([b".."], 1)], first_row, 2),
        ([regular, ([b"a/b"], 0)], first_row, 2),
        ([regular, ([b"a\nb"], 1)], first_row, 2),
        ([regular, ([b"a\x7fb"], 0)], first_row, 2),
        ([regular, ([b"A"], 2)], first_row, 2),
    ]
    for entries, expected, status in cases:
        archive = root / "sample.ltar"
        raw = root / "sample.olean"
        cached_imports(archive, entries)
        raw.write_bytes(run(bin_dir / "mathlib-ltar", "--cat", archive, "mod.olean"))
        if entries == [regular, runtime, regular]:
            check_reentrant_visit(raw)
        for suffix in ("ltar", "olean"):
            reader = bin_dir / f"mathlib-{suffix}"
            path = root / f"sample.{suffix}"
            assert run(reader, "--imports", path, status=status) == expected, (entries, suffix)
            if status == 0 and entries:
                with open("/dev/full", "wb") as no_space:
                    run(reader, "--imports", path, status=2, out=no_space)
            run(reader, "--imports", path, "extra", status=2)
            run(reader, "--imports", root / "missing", status=2)
print("direct imports passed on raw and compressed modules")
