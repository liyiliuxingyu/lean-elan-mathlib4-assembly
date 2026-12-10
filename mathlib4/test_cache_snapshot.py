# SPDX-License-Identifier: Apache-2.0
"""Check the native LTAR snapshot ABI, including changes during and after the read."""
import ctypes as C
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import threading


NAME = b"0123456789abcdef.ltar"


def main():
    snapshot = C.CDLL(str(Path(sys.argv[1]).resolve())).mathlib_cache_snapshot
    snapshot.argtypes = [C.c_int, C.c_char_p, C.c_char_p, C.POINTER(C.c_void_p), C.POINTER(C.c_size_t)]
    snapshot.restype = C.c_long
    munmap = C.CDLL(None).munmap
    munmap.argtypes = [C.c_void_p, C.c_size_t]
    munmap.restype = C.c_int
    payload = bytes(range(256)) * 1024 + b"unaligned tail"
    damaged = b"?" * len(payload)
    checksum = hashlib.sha256(payload).hexdigest().encode()

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        archive = root / NAME.decode()
        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)

        def check(*, name=NAME, digest=checksum, expect=0, descriptor=fd, while_mapped=None):
            ptr = C.c_void_p(1)
            size = C.c_size_t(1)
            # Manifest fields are immediately followed by other bytes.
            rc = snapshot(descriptor, name + b"!", digest + b"!", C.byref(ptr), C.byref(size))
            if expect is not None:
                assert rc == expect, (name, rc, expect)
            if rc == 0:
                try:
                    assert ptr.value and size.value == len(payload)
                    if while_mapped:
                        while_mapped()
                    assert C.string_at(ptr, size.value) == payload
                finally:
                    assert munmap(ptr, size) == 0
            else:
                assert rc in (-1, -2) and ptr.value is None and size.value == 0, (rc, ptr, size)
            return rc

        try:
            check(expect=-1)                                  # missing
            archive.mkdir()
            check(expect=-1)                                  # directory
            archive.rmdir()
            os.mkfifo(archive)
            check(expect=-1)                                  # avoid blocking on a FIFO
            archive.unlink()
            archive.write_bytes(b"")
            check(digest=hashlib.sha256(b"").hexdigest().encode(), expect=-1)
            archive.write_bytes(payload)
            check(descriptor=-1, expect=-1)
            check(digest=checksum.upper())
            for name_arg, digest_arg in ((None, checksum), (NAME, None)):
                ptr, size = C.c_void_p(1), C.c_size_t(1)
                assert snapshot(fd, name_arg, digest_arg, C.byref(ptr), C.byref(size)) == -1
                assert ptr.value is None and size.value == 0
            ptr, size = C.c_void_p(1), C.c_size_t(1)
            assert snapshot(fd, NAME, checksum, None, C.byref(size)) == -1 and size.value == 0
            assert snapshot(fd, NAME, checksum, C.byref(ptr), None) == -1 and ptr.value is None
            for name in [b"../1234567890123.ltar", b"g" + NAME[1:], NAME[:16] + b".ltax", b"\0" + NAME[1:]]:
                check(name=name, expect=-1)
            for at in range(64):
                check(digest=checksum[:at] + b"~" + checksum[at+1:], expect=-1)
                bad = b"1" if checksum[at] == ord("0") else b"0"
                check(digest=checksum[:at] + bad + checksum[at+1:], expect=-2)

            def replace():
                alternate = root / "download.tmp"
                alternate.write_bytes(damaged)
                alternate.replace(archive)

            check(while_mapped=replace)
            check(expect=-2)
            archive.write_bytes(payload)
            check(while_mapped=lambda: archive.write_bytes(b""))
            check(expect=-1)
            original_fds = len(os.listdir("/proc/self/fd"))
            archive.write_bytes(damaged)
            def vm_pages():
                return int(Path("/proc/self/statm").read_text().split()[0])

            baseline_pages = vm_pages()
            for _ in range(64):
                check(expect=-2)
            assert vm_pages() <= baseline_pages + 32
            assert original_fds == len(os.listdir("/proc/self/fd"))

            # Race an in-place writer and atomic replacement. Any successful read
            # must contain every expected byte, also after the file changes again.
            stop = threading.Event()

            def writer():
                while not stop.is_set():
                    archive.write_bytes(payload)
                    replace()
                    archive.write_bytes(b"")
                    archive.write_bytes(payload[:1000])

            thread = threading.Thread(target=writer)
            thread.start()
            try:
                for _ in range(100):
                    check(expect=None)
            finally:
                stop.set()
                thread.join()
            archive.write_bytes(payload)
            check()
            renamed = root / "REAL.LTAR"
            archive.rename(renamed)
            archive.symlink_to(renamed)
            check()                                           # symlink to a verified regular file
        finally:
            os.close(fd)
    print("LTAR snapshot: checked read/EOF, SHA-256, ownership, file changes, invalid inputs and FD cleanup passed")


if __name__ == "__main__":
    main()
