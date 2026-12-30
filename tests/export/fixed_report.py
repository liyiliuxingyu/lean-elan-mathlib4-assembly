#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check file coverage and the independently decoded GNU index for the full module library."""
import argparse
from collections import Counter
import json
from pathlib import Path
from struct import unpack_from
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"tools"))
from assembly_export import require
from check_exports import audit_exports, read_header
from pack_fixture import canonical, digest
from fixed_sample import sha256_stream


def sections(obj, windows):
    """Derive code intervals from the object, without reading the text."""
    if windows:
        require(obj[:2] == b"\x64\x86" and obj[16:18] == b"\0\0", "wrong COFF")
        count, = unpack_from("<H", obj, 2)
        for i in range(count):
            base = 20 + i * 40
            size, pos = unpack_from("<II", obj, base + 16)
            flags, = unpack_from("<I", obj, base + 36)
            if size and flags & 0x20000020:
                yield i + 1, pos, pos + size
    else:
        require(obj[:6] == b"\x7fELF\x02\x01" and obj[18:20] == b"\x3e\0", "wrong ELF")
        offset, = unpack_from("<Q", obj, 40)
        stride, count = unpack_from("<HH", obj, 58)
        require(stride == 64, "ELF section size")
        for i in range(1, count):
            kind, flags, _, pos, size = unpack_from("<IQQQQ", obj, offset + i * stride + 4)
            if size and kind != 8 and flags & 4:
                yield i, pos, pos + size


def measure(obj, source, windows):
    require(source.startswith(b".image64 COFF\n" if windows else b".image64 ELF\n") and
            source.endswith(f"{len(obj):08x}\t.end\n".encode("ascii")), "file type or length")
    cursor = total = instructions = blocks = inline = padding = 0
    for section, begin, end in sections(obj, windows):
        label = source.find(b"\t.code ", cursor)
        require(label >= 9 and source[label-9:label+15] ==
                f"\n{begin:08x}\t.code {section:08x}".encode("ascii"), ("section", section, begin))
        start = source.index(b"\n", label) + 1
        stop = source.index(b"\t.endcode\n", start) - 8
        require(source[stop:stop+8] == f"{end:08x}".encode("ascii")
                and source[start:start+8] == f"{begin:08x}".encode("ascii")
                and 0 < begin < end <= len(obj), "wrong code boundaries")
        require(source.find(b"\t.hex ", start, stop) < 0, "untyped bytes in executable section")
        literals = source.count(b"\t.", start, stop)
        if literals:
            # Some runtime objects include typed literals among instructions.
            rows = [v[9:].split()[0] for v in source[start:stop].splitlines() if v[9:10] == b"."]
            require(set(rows) <= {b".nops", b".byte", b".word", b".long", b".quad", b".8byte",
                                  b".tfloat", b".asciz"}, set(rows))
            literals = len(rows)
            padding += rows.count(b".nops")
            inline += literals - rows.count(b".nops")
        instructions += source.count(b"\n", start, stop) - literals
        cursor = stop + 8
        total += end - begin
        blocks += 1
    require(source.count(b"\t.code ") == source.count(b"\t.endcode\n") == blocks, "extra section")
    return dict(objects=1, object_bytes=len(obj), source_bytes=len(source), code_sections=blocks,
                code_section_bytes=total, instructions=instructions, inline_data_lines=inline,
                nop_directives=padding,
                fixup_notes=source.count(b"\t# fixup "), hex_lines=source.count(b"\t.hex "))


def report(images, rebuilt, platform):
    ref = json.loads((Path(__file__).parent / f"PACKED-{platform.upper()}.json").read_bytes())
    manifest = (images / "ASSEMBLY.json").read_bytes()
    catalog = json.loads(manifest)
    require(catalog["format"] == "LeanAsm.image64.v1" and len(catalog["files"]) == 12134
            and catalog["native"] == ref["files"]["NATIVE.json"], "wrong source profile")
    for name in ("MODULES.tsv", "NATIVE.json"):
        b = (images / name).read_bytes()
        require(b == (rebuilt / name).read_bytes() and digest(b) == ref["files"][name], name)
    table = (images/"MODULES.tsv").read_bytes().decode("ascii").splitlines()
    files = catalog["files"].copy()
    totals = Counter()
    for path, h in ref["files"].items():
        if path.startswith("LICENSES/"):
            b = (images/path).read_bytes()
            require(files.pop(path) == digest(b) == h and b == (rebuilt/path).read_bytes(), path)
    with (rebuilt/"libLeanAsm.a").open("rb") as stream:
        stamp = sha256_stream(stream)
        require(stamp == ref["files"]["libLeanAsm.a"], "archive digest")
        stream.seek(0)
        index = audit_exports(stream, platform)
        require(index == ref["index"], "index counts")
        stream.seek(8)
        _, size = read_header(stream.read(60))
        stream.seek(size, 1)
        for row in table[1:]:
            module, _, _, member, _, expected, _ = row.split("\t")
            if member.startswith("programs/"):
                raw = (rebuilt/member).read_bytes()
            else:
                key, size = read_header(stream.read(60))
                require(key == (member+"/").encode("ascii"), member)
                raw = stream.read(size)
                stream.seek(size % 2, 1)
            name = f"src/{module}.s"
            text = (images/name).read_bytes()
            require(digest(text) == files.pop(name) and digest(raw) == expected, name)
            totals.update(measure(raw, text, platform == "windows"))
        require(not stream.read(1) and not files and totals["objects"] == 12120, "input coverage")
    return dict(platform=platform, index=index, totals=dict(totals),
                archive_sha256=stamp, source_manifest_sha256=digest(manifest))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform", choices=["windows", "linux"])
    parser.add_argument("images", type=Path)
    parser.add_argument("rebuilt", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    result = report(args.images, args.rebuilt, args.platform)
    with args.out.open("xb") as dest:
        dest.write(canonical(result))
    print(result)
