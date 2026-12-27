#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Small COFF archive example with independent expected bytes, used on both hosts."""
from pathlib import Path
import struct
import sys

from pack_fixture import digest, header
from image_fixture import reference
import object_fixture


def member(name, raw, ms=False):
    fields = header(name, len(raw))
    if name == "/" and not ms:
        fields = fields[:40] + b"644     " + fields[48:]
    return fields + raw + b"\n" * (len(raw) % 2)


def archive(kind, entries):
    long_names = body = b""
    symbols = []
    positions = []
    for i, (key, obj, symbol) in enumerate(entries):
        positions.append(len(body))
        if symbol:
            symbols.append((symbol, i))
        if kind == "I":
            label = "/" + str(len(long_names))
            long_names += key.encode("ascii") + b"/\n"
        else:
            label = key + "/"
        body += member(label, obj)
    names = b"".join(n + b"\0" for n, _ in symbols)
    n = len(symbols)
    extra = member("//", long_names) if long_names else b""
    ms = kind == "C"
    size = 68 + 4 * (1 + n) + len(names) + len(names) % 2 + len(extra)
    if ms:
        size += 68 + 4 * len(positions) + 2 * n + len(names) + len(names) % 2
    offsets = [size + p for p in positions]
    first = struct.pack(">" + "I" * (n+1), n, *(offsets[i] for _, i in symbols)) + names
    if ms:
        first += b"\0" * (len(names) % 2)
        second = struct.pack("<" + "I" * (2+len(offsets)), len(offsets), *offsets, n)
        second += b"".join(struct.pack("<H", i+1) for _, i in sorted(symbols))
        second += b"".join(k + b"\0" for k, _ in sorted(symbols)) + b"\0" * (len(names) % 2)
        extra = member("/", second, True)
    return b"!<arch>\n" + member("/", first, ms) + extra + body


def fixture():
    sources = {}
    output = {}
    units = []
    lines = []
    for i, symbol in enumerate((b"zeta", b"demo", b"base", b"")):
        obj = object_fixture.sample().replace(b"demo", symbol or b"demo")
        if not symbol:
            at = obj.index(b"demo\0\0\0\0") + 16
            if obj[at] != 2:
                raise ValueError("unexpected storage class")
            obj = obj[:at] + b"\x03" + obj[at+1:]
        key = f"e{i:03}"
        text = reference(obj, True)
        sources["Images/" + key + ".s"] = text
        units.append((obj, symbol, f"{digest(text)}\t{key}.o\t{digest(obj)}\n"))

    def add(kind, name, pairs):
        result = archive(kind, [(label, *units[i][:2]) for label, i in pairs])
        output[name] = result
        lines.append(f"{kind}\t{name}\t{digest(result)}\n")
        for label, i in pairs:
            lines.append(f"M\t{label}\t{units[i][2]}")

    add("G", "libproject.rlib", [("m000.o", 0)])
    add("G", "libempty.rlib", [("m000.o", 3)])
    add("C", "libstandard.rlib", [("module.o", i) for i in (0, 1, 2)])
    add("I", "00-imports/libexample.a", [("example_dll_s00001.o", 2), ("example_dll_tail.o", 0)])
    output["start.o"] = units[1][0]
    lines.append("O\tstart.o\t" + units[1][2])
    # A harmless option, not an executable build. The packer never runs it.
    sources["link.rsp"] = output["link.rsp"] = b'"--version"\n'
    lines.append("R\tlink.rsp\t" + digest(output["link.rsp"]) + "\n")
    sources["ELAN.tsv"] = "".join(lines).encode("ascii")
    return sources, output


def write(folder):
    data, _ = fixture()
    folder.mkdir(parents=True)
    (folder / "Images").mkdir()
    for name, raw in data.items():
        (folder / name).write_bytes(raw)
    print("Elan archive sample", digest(data["ELAN.tsv"]))


if __name__ == "__main__":
    write(Path(sys.argv[1]))
