#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Two self-contained members and an independently calculated GNU symbol index."""
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "windows"), str(ROOT / "linux")]


def digest(data):
    return sha256(data).hexdigest()


def canonical(item):
    return (json.dumps(item, sort_keys=True, indent=2) + "\n").encode()


def header(name, n):
    mode = "0" if name == "/" else "644"
    return f"{name:<16}{0:<12}{0:<6}{0:<6}{mode:<8}{n:<10}\x60\n".encode("ascii")


def fixture(platform, count=2):
    if platform == "windows":
        import object_fixture as obj
        target = "x86_64-w64-windows-gnu"
    elif platform == "linux":
        import elf_fixture as obj
        target = "x86_64-unknown-linux-gnu"
    else:
        raise ValueError(platform)
    if count not in (1, 2):
        raise ValueError(count)
    raw = obj.sample()
    data = {}
    rows = ["module\tkind\tpackage\tmember\tinitializer\tobject_sha256\timports"]
    defs = (b"demo", b"demq")[:count]
    names = b"".join(sym + b"\0" for sym in defs)
    n = 4 + 4 * count + len(names)
    if n % 2:
        names += b"\0"
        n += 1
    entries, members = [], b""
    for i, sym in enumerate(defs):
        name = f"Demo.Unit{i}"
        key = f"m{i:06d}.o"
        source = obj.SOURCE.replace(b"demo", sym)
        binary = raw.replace(b"demo", sym)
        data[f"src/Demo/Unit{i}.s"] = source
        rows.append("\t".join([name, "sdk", "fixture", key, sym.decode(), digest(binary), ""]))
        entries.append(68 + n + len(members))
        members += header(key + "/", len(binary)) + binary + b"\n" * (len(binary) % 2)
    index = pack(f">{count+1}I", count, *entries) + names
    library = b"!<arch>\n" + header("/", n) + index + members
    table = ("\n".join(rows) + "\n").encode("ascii")
    meta = canonical(dict(schema=1, members=count, programs={}, target=target, platform=platform,
                          archive_sha256=digest(library), modules_sha256=digest(table)))
    catalog = canonical(dict(schema=1, native=digest(meta), licenses={},
                             sources={k: digest(v) for k, v in data.items()}))
    data.update({"NATIVE.json": meta, "MODULES.tsv": table, "ASSEMBLY.json": catalog})
    return data, library


def image_fixture(platform, typed=False):
    """Use deterministic image sources with independent GNU index bytes."""
    from image_fixture import reference
    if platform == "windows":
        import object_fixture as obj
    elif platform == "linux":
        import elf_fixture as obj
    else:
        raise ValueError(platform)
    _, expected = fixture(platform)
    files = {}
    table = []
    for i, (name, symbol) in enumerate([("u015", b"demo"), ("s009", b"demq")]):
        raw = obj.sample().replace(b"demo", symbol)
        if i:
            # Exercise VEX encoding without ever executing an AVX instruction.
            # The two COFF fixups deliberately appear in reverse order.
            original = raw
            start = 220 if platform == "windows" else 64
            raw = raw[:start+22] + b"\xc5\xf9\xef\xc0" + raw[start+26:]
            if platform == "windows":
                raw = raw[:18] + b"\x04\0" + raw[20:247] + raw[257:267] + raw[247:257] + raw[267:]
            if expected.count(original) != 1:
                raise ValueError("missing example object")
            expected = expected.replace(original, raw)
        text = reference(raw, platform == "windows", typed).replace(b"demo", symbol)
        if i:
            text = text.replace(b"\tpxor\txmm0, xmm0", b"\tvpxor\txmm0, xmm0, xmm0")
        files[name + ".s"] = text
        table.append(f"{name}.o\t{digest(raw)}\n")
        expected = expected.replace(f"m{i:06}.o/".encode(), (name + ".o/   ").encode())
    files["MEMBERS.tsv"] = "".join(table).encode("ascii")
    return files, expected


def write_images(platform, folder):
    data, lib = image_fixture(platform)
    folder.mkdir(parents=True)
    for name, content in data.items():
        (folder / name).write_bytes(content)
    (folder.parent / "ImageExpected.a").write_bytes(lib)


def write_example(platform, folder, count=2):
    data, lib = fixture(platform, count)
    folder.mkdir(parents=True)
    for name, content in data.items():
        dest = folder / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
    return lib


def expected(library):
    return (b"SHA256 " + digest(library).encode() +
            b"\nMATCH: all objects and the indexed library verified.\n")


if __name__ == "__main__":
    archive = write_example(sys.argv[1], Path(sys.argv[2]))
    print(digest(archive))
    if len(sys.argv) == 4:
        write_images(sys.argv[1], Path(sys.argv[3]))
