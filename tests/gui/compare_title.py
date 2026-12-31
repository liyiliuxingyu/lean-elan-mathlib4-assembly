#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check a fixed-width title change in a rebuilt dialog, COFF and GUI."""
import argparse
import hashlib
import json
from pathlib import Path
from struct import unpack_from

SOURCE = "汇编与机器码"
SAMPLE = "我的汇编窗口"
PINS = {
    "LeanFieldDesk.exe": "eac197be44d768376a1b477a70a4748e2fd5cee6f61ecbdb2067be6fae40f987",
    "object.o": "35b98aa3e4eeadd849bddd3a5a0ecabaecba3c35a840b7bde41bfcd06be720d2",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def word(data, pos):
    return unpack_from("<H", data, pos)[0]


def dword(data, pos):
    return unpack_from("<I", data, pos)[0]


def checksum(data, field):
    # The PE checksum is computed with its four bytes taken as zero.
    total = 0
    for i in range(0, len(data), 2):
        if not field <= i < field+4:
            total += int.from_bytes(data[i:i+2], "little")
            total = (total & 65535) + (total >> 16)
    return total + len(data)


def folded(words):
    n = sum(words)
    while n > 65535:
        n = (n & 65535) + (n >> 16)
    return n


def inspect(base, title):
    original, changed = (text.encode("utf-16le") for text in [SOURCE, title])
    require(len(original) == len(changed) and original != changed, "use a new six-unit UTF-16 title")
    result = {"source": SOURCE, "title": title}
    for name, left, right in [("object", "object.o", "Custom.o"),
                              ("image", "LeanFieldDesk.exe", "CustomDesk.exe")]:
        a, b = (base.joinpath(k).read_bytes() for k in (left, right))
        require(digest(a) == PINS[left] and len(a) == len(b), left)
        start = a.index(original)
        end = start + len(original)
        require(a.count(original) == 1 and b[start:end] == changed, "title bytes")
        offsets = [i for i in range(len(a)) if a[i] != b[i]]
        record = {"length": len(a), "start": start, "changes": offsets,
                  "before": digest(a), "after": digest(b)}
        allowed = set(range(start, end))
        if name == "image":
            header = dword(a, 60)
            opt = header+24
            field = opt+64
            require(a[header:header+4] == b"PE\0\0" and word(a, opt) == 0x20b, "PE32+")
            require(word(a, opt+68) == 2, "GUI")
            allowed.update(range(field, field+4))
            checks = [checksum(data, field) for data in (a, b)]
            require(checks == [dword(data, field) for data in (a, b)], "file checksums")
            section = opt+word(a, header+20)
            ranges = {}
            for n in range(word(a, header+6)):
                i = section+n*40
                key = a[i:i+8].rstrip(b"\0").decode("ascii")
                virtual, rva, size, file = unpack_from("<4I", a, i+8)
                ranges[key] = {"start": file, "raw": size, "rva": rva, "length": virtual}
                if key == ".text":
                    require(a[file:file+size] == b[file:file+size], "machine code changed")
                    ranges[key]["sha256"] = digest(a[file:file+size])
                if key == ".rsrc":
                    require(file <= start < end <= file+virtual, "outside resources")
                    require(start-file == result["object"]["start"]-60, "COFF vs PE")
                    for q in [128, 144]:
                        require(dword(a, file+q) == rva+dword(raw, 60+q), "resource RVA")
            require(".text" in ranges and ".rsrc" in ranges, "missing sections")
            other = folded(word(a, i) for i in range(0, len(a), 2)
                           if not (field <= i < field+4 or start <= i < end))
            for s, expect in zip([original, changed], checks):
                require(folded([other, *unpack_from("<6H", s)]) + len(a) == expect, "reduced checksum")
            record.update(sections=ranges, checksum_at=field, checksums=checks, other=other)
        else:
            raw = a
            require(a[20:28] == b".rsrc\0\0\0" and dword(a, 40) == 60, "COFF")
            require(word(a, 52) == 2, "relocation count")
        require(set(offsets) <= allowed, "unexpected changed bytes")
        result[name] = record
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--title", default=SAMPLE)
    args = cli.parse_args()
    print(json.dumps(inspect(args.folder, args.title), indent=2, ensure_ascii=False, sort_keys=True))
