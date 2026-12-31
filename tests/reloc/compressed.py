#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare Elan's inflater with zlib and test compressed ELF relocation boundaries."""
from argparse import ArgumentParser
from pathlib import Path
from struct import pack, pack_into, unpack_from
import subprocess
import tempfile
import zlib

from check import elf
from verify import require, verify


def sample(data, rows, level=6, flags=0x800, kind=1, reserved=0, align=1,
           length=None, payload=None, split=False):
    obj = elf(data=rows)
    at, = unpack_from("<Q", obj, 40)
    blob = bytearray(obj[:at])
    headers = bytearray(obj[at:])
    length = len(data) if length is None else length
    frame = pack("<IIQQ", kind, reserved, length, align)
    frame += zlib.compress(data, level) if payload is None else payload
    # Leave the old range as padding. Point section 2 into the new space.
    pack_into("<Q", headers, 2*64+8, flags)
    pack_into("<QQ", headers, 2*64+24, len(blob), len(frame))
    blob.extend(frame)
    if split:
        # Redirect the second table to another compressed target. The same
        # virtual offsets are legal when they refer to different sections.
        pack_into("<I", headers, 5*64+44, 2)
        name, = unpack_from("<I", headers, 2*64)
        headers.extend(pack("<IIQQQQIIQQ", name, 1, flags, 0, len(blob), len(frame), 0, 0, 1, 0))
        blob.extend(frame)
        # Both RELA tables must follow their respective targets.
        headers[5*64:] = headers[7*64:] + headers[5*64:7*64]
        pack_into("<I", headers, 7*64+44, 5)
        pack_into("<H", blob, 60, 8)
    pack_into("<Q", blob, 40, len(blob))
    return bytes(blob + headers)


def tests(tool, folder):
    def command(*args, rc=0):
        result = subprocess.run([tool, *args], cwd=folder, stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=60)
        require(result.returncode == rc, (args, result.returncode, result.stderr[-190:]))

    raw = b"Source file and line number\0" * 64
    end = len(raw)
    rows = [(end-8, 2, 1, -1), (0, 3, 10, 0)]
    data = zlib.compress(raw)
    require(len(data) < end-32, "compressed sample")
    good = [sample(raw, rows, level=n) for n in (0, 1, 6, 9)]
    good += [sample(raw, rows, align=n, flags=0x830) for n in (0, 16)]
    good += [sample(bytes(4096), [(1, 2, 4, -4)], split=True),
             sample(bytes(1024**2), [(1024**2-4, 1, 2, 4)])]
    for i, buf in enumerate(good):
        obj = str(i) + ".o"
        src = str(i) + ".s"
        dst = str(i) + ".back"
        (folder/obj).write_bytes(buf)
        command("dump", obj, src)
        command("build", src, dst)
        command("check", dst, src)
        require((folder/dst).read_bytes() == buf, i)
        verify(buf, (folder/src).read_bytes())

    bad = [sample(raw, rows, length=n) for n in [0, 1, end-1, end+1, 0x1000001, 2**40]]
    bad += [sample(raw, rows, flags=f) for f in [0x801, 0x802, 0x804, 0x100800]]
    bad += [sample(raw, rows, kind=2), sample(raw, rows, reserved=1),
            sample(raw, rows, align=3), sample(raw, [(end-7, 1, 1, 0)]),
            sample(raw, [(end-3, 1, 10, 0)]), sample(raw, rows + [(end-4, 2, 10, 0)])]
    bad += [sample(raw, rows, payload=b) for b in [
        b"", data[:7], data[:-1], data+b"\0", data+data, b"\x78\x00"+data[2:],
        b"\x78\x20"+data[2:], b"\x68"+data[1:], data[:2]+b"\xff"+data[3:],
        data[:-1]+bytes([data[-1]^1]),
    ]]
    for i, buf in enumerate(bad):
        (folder/"bad.o").write_bytes(buf)
        command("dump", "bad.o", "bad.s", rc=1)
        require(not (folder/"bad.s").exists(), ("partial", i))

    src = (folder/"2.s").read_bytes()
    # Locate the on-disk checksum in a .hex row without assuming line breaks.
    original = good[2]
    table = unpack_from("<Q", original, 40)[0]
    offset, size = unpack_from("<QQ", original, table+2*64+24)
    last = offset+size-1
    for line in src.splitlines():
        if b"\t.hex " not in line:
            continue
        at = int(line[:8], 16)
        h = bytearray.fromhex(line[14:].decode())
        if at <= last < at+len(h):
            h[last-at] ^= 1
            (folder/"tampered.s").write_bytes(src.replace(line, line[:14]+h.hex().encode(), 1))
            break
    require((folder/"tampered.s").is_file(), "missing checksum")
    command("build", "tampered.s", "missing.o", rc=1)
    require(not (folder/"missing.o").exists(), "partial object")
    print("PASS", len(good), "zlib samples,", len(bad), "refusals and modified listing rejected")


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("tool", type=Path)
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as td:
        tests(args.tool.resolve(strict=True), Path(td))
