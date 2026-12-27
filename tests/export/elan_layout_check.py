#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independent checks for the fixed-layout Elan linker and optional release files."""
import argparse
from collections import Counter
import json
from pathlib import Path
from struct import pack, pack_into, unpack_from
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "windows"))
import elan_layout as layout
import elan_rebuild as kit
from elan_startup import catalog, expected
from rebuild_sdk import digest, require


def reference():
    p = kit.profile()
    ref = json.loads((ROOT / "tests/export/ELAN-IMAGES.json").read_bytes())
    files = expected(catalog())
    require(ref["executable"] == p["executable"] and
            Counter(Path(k).suffix for k in files) == {".rlib": 160, ".a": 9, ".o": 8, ".rsp": 1}
            and len(files) == 178 and len(kit.products()) == 179, "Elan input profile")
    require(kit.report().splitlines()[-1] == (p["executable"]+"  elan.exe").encode("ascii"),
            "wrong program report")
    n = p["counts"]
    require(n["codeBytes"] + n["nopBytes"] == 6386432 and n["codeGaps"] == 201 and
            n["type1"] + n["type3"] + n["type4"] + n["type11"] == n["relocations"] == 281461 and
            n["symbols"] == n["auxSymbols"] + n["inputSymbols"] + n["otherSymbols"] == 36117 and
            (n["bytes"], n["members"], n["sections"], n["importMarkers"]) ==
            (14736064, 699, 8741, 32), "Elan counts")
    require(set(k for k in kit.controls() if k.endswith(".exe")) == set(kit.TOOLS)
            and not any(k.endswith((".o", ".a", ".dll", ".rlib")) for k in kit.controls()),
            "unexpected binary tools")
    print("Elan profile: 177 inputs plus response file, 281,461 fixups, 36,117 symbol rows")
    return p


def read_plan(b, p):
    n = p["counts"]
    magic, size, image, head, strings, count, osym, meta, end, gaps, begin, ctor, bases, pdata, dtor = (
        unpack_from("<8s14I", b))
    require(magic == b"LAYOUT90" and len(b) == size == n["layoutBytes"] and
            image == n["bytes"] and head == 1024 and count == n["members"] and meta == 0 and
            1088 < osym < end == begin and gaps == n["codeGaps"] and end+8*gaps == size and
            bases == n["baseRelocations"] and pdata == 12*n["exceptionRows"],
            "bad layout directories")
    header = b[64:1088]
    pe = unpack_from("<I", header, 60)[0]
    require(pe == 128 and header[pe:pe+8] == b"PE\0\0\x64\x86\x0e\0", "PE signature")
    coff, nsym = unpack_from("<II", header, pe+12)
    require(nsym == n["symbols"] and coff+18*nsym+strings == image, "bad PE file range")
    ranges = []
    for i in range(14):
        length, rva, span, ptr = unpack_from("<4I", header, 400 + 40*i)
        require(length and (not ranges or rva >= ranges[-1][1])
                and ((not span and i == 5) or (length <= span and 1024 <= ptr < ptr+span <= coff)),
                "PE section range")
        ranges.append((rva, rva+length))
    require(ranges[2][0] <= ctor < ctor+8 <= dtor <= ranges[2][1]-8 and
            ranges[3][1]-ranges[3][0] == pdata, "CRT/DWARF profile")
    pos, sections = 1088, 0
    members = []
    for _ in range(count):
        slot, start, length = unpack_from("<III", b, pos)
        require(slot < n["inputs"] and 0 < length <= 65535 and pos+12+4*length <= osym,
                "member outside layout")
        members.append((slot, start))
        pos += 12
        for rva in unpack_from(f"<{length}I", b, pos):
            if rva:
                require(any(a <= rva < z for a, z in ranges), "bad section RVA")
                sections += 1
        pos += 4*length
    require(len(set(members)) == count and pos == osym and
            sections == n["sections"]+n["importMarkers"], "bad member directory")
    # Each primary descriptor begins with (member, symbol, string offset),
    # or with (0xffffffff, name length, string offset) for a synthetic row.
    # Existing function/section auxiliaries depend on the original COFF row.
    # A second pass below decodes those with the actual input files.
    at, total = ranges[0][0], 0
    for i in range(gaps):
        rva, length = unpack_from("<II", b, begin+8*i)
        require(at <= rva and 0 < length <= 64 and rva+length <= ranges[0][1], "bad NOP range")
        at = rva + length
        total += length
    require(total == n["nopBytes"] and ranges[0][1]-ranges[0][0] == total+n["codeBytes"],
            "wrong text coverage")
    return members


def symbols(b, p, members, folder):
    files = [(folder / k).read_bytes() for k in layout.paths()]
    osym = unpack_from("<I", b, 28)[0]
    end = unpack_from("<I", b, 36)[0]
    strings = unpack_from("<I", b, 20)[0]
    pos, counts = osym, Counter()
    while pos < end:
        member, ordinal, ptr = unpack_from("<III", b, pos)
        pos += 12
        require(ptr < strings, "bad string offset")
        if member == 0xffffffff:
            _, sec, _, cl, aux = unpack_from("<IhHBB", b, pos)
            pos += 10
            name = b[pos:pos+ordinal]
            require(0 < ordinal <= 4096 and all(32 <= c <= 126 for c in name)
                    and b[pos+ordinal] == 0 and bool(ptr) == (ordinal > 8), "wrong symbol name")
            pos += ordinal+1
            counts["otherSymbols"] += 1
            if aux:
                where, length = unpack_from("<II", b, pos)
                require(name == b".file" and cl == 103 and sec == -2 and aux <= 3 and
                        0 < length <= 128 and
                        (where+length < strings if where else length <= 18*aux) and
                        all(32 <= c <= 126 for c in b[pos+8:pos+8+length]) and
                        b[pos+8+length] == 0, "source filename record")
                pos += length+9
                counts["fileSymbols"] += 1
        else:
            require(member < len(members), "member ordinal")
            slot, at = members[member]
            data = files[slot]
            base, size = unpack_from("<II", data, at+8)
            require(ordinal < size, "COFF symbol ordinal")
            row = at + base + 18*ordinal
            section, typ, cl, aux = unpack_from("<hHBB", data, row+12)
            require(section > 0 and aux <= 1, "input symbol section")
            if aux:
                limit = unpack_from("<I", b, pos)[0]
                pos += 4
                if limit != 0xffffffff:
                    require(typ == 32 and limit <= p["counts"]["symbols"], "function range")
                    counts["functionEnds"] += 1
            counts["inputSymbols"] += 1
        counts["auxSymbols"] += aux
        counts["symbols"] += 1+aux
    require(pos == end and all(counts[k] == p["counts"][k] for k in
            ("symbols", "auxSymbols", "fileSymbols", "functionEnds", "inputSymbols", "otherSymbols")),
            "invalid symbol directory")


def fails(fn, *args, reason=None):
    try:
        fn(*args)
    except ValueError as e:
        if reason and reason not in str(e):
            raise AssertionError(f"expected {reason!r}, got {e!r}") from e
        return
    raise AssertionError("bad data accepted")


def negative():
    # Exercise the same checks without any toolchain or external binaries.
    class Image:
        segments = {".text": (0x1000, 2, 1)}
        data = b"\0\x90\xc3"

    fails(layout.gaps, Image(), {".text": [(0x1000, 0x1001)]}, reason="unexpected code")
    fails(layout.gaps, Image(), {".text": [(0x1000, 0x1002), (0x1001, 0x1002)]},
          reason="overlapping")
    fails(list, layout.records(pack("<8sIhHBB", b"symbol", 1, 1, 0, 2, 1), (0, 1, 18)),
          reason="auxiliary count")
    fails(kit.validate, {"bin/ld.exe": "0"*64})
    print("Bad code gap, overlap, auxiliary count and incomplete kit refused")


def check_layout(path, p, folder):
    blob = path.read_bytes()
    require(digest(blob) == p["layout"], "layout digest")
    members = read_plan(blob, p)
    bad = [(0, 0), (8, len(blob)-1), (12, 4096), (16, 0), (20, 1), (24, 1025), (28, 0),
           (32, 1), (36, 0), (40, 0), (44, len(blob)), (48, 0), (52, 0), (56, 1), (60, 0),
           (64+60, 0), (64+128, 0), (1088, 177), (1096, 0), (1100, 0xffffffff),
           (len(blob)-8, 0), (len(blob)-4, 65)]
    for pos, value in bad:
        changed = bytearray(blob)
        pack_into("<I", changed, pos, value)
        fails(read_plan, changed, p)
    print("Checked layout ranges and rejected", len(bad), "structural mutations")
    if folder:
        for key, h in expected(catalog()).items():
            require(digest((folder / key).read_bytes()) == h, "input " + key)
        symbols(blob, p, members, folder)
        print("Checked input symbol and auxiliary descriptors")


def main():
    ps = argparse.ArgumentParser(description=__doc__)
    ps.add_argument("--layout", type=Path, help="elan.layout")
    ps.add_argument("--kit", type=Path, help="pristine Elan-Rebuild folder")
    ps.add_argument("--reference", type=Path, help="GNU link directory with link.map")
    ps.add_argument("--run", type=Path, help="Run-* from ElanRebuild.exe")
    a = ps.parse_args()
    p = reference()
    negative()
    if a.kit:
        files = kit.verify(a.kit.resolve(strict=True))
        require(len(files) == 1617 and
                {k for k in files if k.lower().endswith((".exe", ".dll", ".a", ".o", ".rlib"))}
                == {kit.EXE, *kit.TOOLS}, "binary contents")
    if a.run:
        kit.verify_run(a.run.resolve(strict=True))
    if a.reference:
        blob, regenerated = layout.derive(a.reference)
        require(regenerated == p and digest(blob) == p["layout"], "layout regeneration")
        if a.run:
            for key in kit.products():
                ref = a.reference / key.removeprefix("Inputs/")
                require((a.run / key).read_bytes() == ref.read_bytes(), "different bytes " + key)
            print("179 files byte-identical to GNU reference")
    for path in (a.layout, a.kit / kit.LAYOUT if a.kit else None):
        if path:
            check_layout(path, p, a.run / "Inputs" if a.run else a.reference)


if __name__ == "__main__":
    main()
