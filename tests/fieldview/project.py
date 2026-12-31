#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independent projection of an object and a verified field listing to offset / bytes / text."""
from collections import Counter
from struct import unpack_from


def require(ok, where):
    if not ok:
        raise ValueError(where)


def records(data):
    require(len(data) >= 16, "short view stream")
    magic, count, reserved = unpack_from("<8sII", data)
    require(magic == b"LEANVIEW" and 0 < count <= 8192 and reserved == 0, "view header")
    offset = 16
    for _ in range(count):
        require(offset + 4 <= len(data), "missing length")
        size, = unpack_from("<I", data, offset)
        offset += 4
        require(0 < size <= len(data) - offset, "view size")
        yield data[offset:offset+size]
        offset += size
    require(offset == len(data), "trailing bytes")


def project(raw, source):
    """Get boundaries solely from .field64 and all hex digits from raw object bytes."""
    lines = source.splitlines(keepends=True)
    header = b".field64 " + (b"ELF\n" if raw.startswith(b"\x7fELF") else b"COFF\n")
    require(lines and lines[0] == header and source.endswith(b"\n"), "listing kind")
    text = bytearray(b"# " + header + b"# offset\tbytes\tinstruction or directive\n")
    live = False
    stats = Counter()
    for index, line in enumerate(lines):
        if line[9:15] == b".code ":
            require(not live, "nested code")
            live = True
            stats["sections"] += 1
            text.extend(b"# " + line)
        elif line[9:] == b".endcode\n":
            require(live, "stray endcode")
            live = False
            text.extend(b"# " + line)
        elif live:
            require(index + 1 < len(lines) and line[8:9] == b"\t", "row")
            start = int(line[:8], 16)
            end = int(lines[index+1][:8], 16)
            require(0 <= start < end <= len(raw), "range")
            mnemonic = line[9:]
            literal = mnemonic.startswith(b'.asciz "')
            if literal:
                require(mnemonic.endswith(b'"\n') and
                        raw[start:end] == mnemonic[8:-2]+b"\0", "inline string")
                stats["strings"] += 1
            else:
                require(end-start <= 15, "instruction exceeds 15 bytes")
            stats["directives" if mnemonic.startswith(b".") else "instructions"] += 1
            stats["bytes"] += end-start
            stats["fixups"] += mnemonic.count(b"\t# fixup ")
            text.extend(line[:9] + raw[start:end].hex().encode() + b"\t" + mnemonic)
    require(not live, "missing endcode")
    return bytes(text), stats
