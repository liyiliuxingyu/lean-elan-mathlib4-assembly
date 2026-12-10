# SPDX-License-Identifier: Apache-2.0
"""Compare the standalone assembly SHA-256 with hashlib, including actual cache inputs."""
import ctypes
import hashlib
from pathlib import Path
import sys


def main():
    digest = ctypes.CDLL(str(Path(sys.argv[1]).resolve())).mathlib_sha256
    digest.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p]
    digest.restype = None
    cases = 0

    def check(data, offset):
        nonlocal cases
        buf = ctypes.create_string_buffer(bytes(offset) + data)
        out = ctypes.create_string_buffer(b"!" * 34, 34)
        digest(ctypes.byref(buf, offset) if data else None, len(data), ctypes.byref(out, 1))
        expected = hashlib.sha256(data).digest()
        if out.raw != b"!" + expected + b"!" or buf.raw[offset:-1] != data:
            raise AssertionError(f"SHA-256 mismatch or buffer overwrite, length={len(data)}, offset={offset}")
        cases += 1

    # Every remainder mod 64, at every source alignment mod 8.
    data = bytes(range(256))
    for size in range(193):
        for offset in range(8):
            check(data[:size], offset)
    for size in (511, 512, 513, 4095, 4096, 4097, 65535, 65536, 65537, 1 << 20):
        check((data * ((size + 255) // 256))[:size], size % 7)
    check(b"abc", 3)
    check(b"a" * 1_000_000, 0)
    print(f"SHA-256 matched hashlib on {cases} synthetic cases")
    for archive in sys.argv[2:]:
        check(Path(archive).read_bytes(), 1)
    if len(sys.argv) > 2:
        print(f"SHA-256 matched hashlib on {len(sys.argv) - 2} external files")


if __name__ == "__main__":
    main()
