#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independent checks for the reviewed x64 linker layouts and the native kit."""
import argparse
from collections import Counter
import json
from pathlib import Path
from struct import unpack_from, pack
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "windows"))
import lean_layout as layout
import lean_rebuild as kit
from link_assembly import hash_path, require


def check_profile():
    meta = kit.profile()
    inputs = kit.link_inputs(meta)
    controls = kit.controls(meta, True)
    require(len(inputs) == 48 and len(controls) == 120 and
            sorted(inputs) == list(inputs), "input order or count")
    require(all(k.endswith((".o", ".a")) for k in inputs), "unexpected input type")
    require([k for k in controls if k.lower().endswith((".exe", ".dll"))] ==
            ["bin/lean-pack.exe"], "external executable")
    require(len(kit.layouts()) == 9 and kit.layouts().items() <= controls.items(), "incomplete plans")
    generated = kit.generate(meta, True)
    require("ld.lld" not in generated and ".rsp" not in generated and
            generated.count(".quad link_plans+") == 9 and generated.count(".layout") == 18,
            "in-process linker table")
    profiles = json.loads((kit.HERE / "lean-layout.json").read_bytes())["layouts"]
    totals = sum((Counter(p["statistics"]) for p in profiles.values()), Counter())
    require((totals["bytes"], totals["selected"], totals["text"], totals["relocations"],
             totals["exceptionRows"], totals["baseRelocations"], totals["symbols"],
             totals["thunks"], totals["layout"]) ==
            (2284812288, 5935232, 1451087643, 64750512, 1187477, 1694878,
             3892783, 1574, 97683198), "layout totals")
    print("Fixed x64 layouts: 48 inputs, 9 images, 64,750,512 relocations")
    return profiles


def must_reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("accepted malformed layout input")


def test_primitives():
    # Synthetic jump: the operand may change, neither opcode nor trailer may.
    raw = b"\xe8" + bytes(4) + b"\xc3"
    src = raw + pack("<IIH", 1, 0, 4)
    target = b"\xe8\x44\x33\x22\x11\xc3"
    require(layout.same_bytes(src, 0, target, 0, 6, 6, 1), "REL32 comparison")
    require(not layout.same_bytes(src, 0, target[:-1] + b"\xc2", 0, 6, 6, 1), "trailer comparison")
    for position, kind in [(1, 0xffff), (4, 4), (1, 1)]:
        broken = raw + pack("<IIH", position, 0, kind)
        must_reject(layout.same_bytes, broken, 0, target, 0, 6, 6, 1)

    class Tiny:
        sections = {b".text": (8, 0x1000, 8, 0)}
        data = b"\xcc\xff\x25" + pack("<i", 0x2000 - 0x1007) + b"\xcc"

        @staticmethod
        def directory(slot):
            require(slot == 12, "not an import jump")
            return 0x2000, 16

    thunks = []
    layout.gap(Tiny, b".text", 0x1000, 0x1008, [], thunks)
    require(thunks == [(0x1001, 0x2000)], "wrong jump")
    for bad in [b"\x90" + bytes(7), b"\xff\x25" + bytes(6)]:
        Tiny.data = bad
        must_reject(layout.gap, Tiny, b".text", 0x1000, 0x1008, [], [])
    print("Operand boundaries, relocation types, IAT bounds and non-thunk code checked")


def verify_layout(path, profile):
    require(path.stat().st_size == profile["size"] and hash_path(path) == profile["sha256"],
            "wrong layout " + path.name)
    b = path.read_bytes()
    s = profile["statistics"]
    (magic, n, out, header, strings, objects, table, regions, meta, thunks, jumps,
     flags, bases, pdata, reserved) = unpack_from("<8s14I", b)
    require((magic, n, out, header, objects, thunks, flags, bases, pdata, reserved) ==
            (b"LAYOUT87", len(b), s["bytes"], 1024, s["members"], s["thunks"],
             0x400000, s["baseRelocations"], 12*s["exceptionRows"], 0), "layout header")
    require(b[64:66] == b"MZ" and b[184:192] == b"PE\0\0\x64\x86\x09\0", "PE header")
    sym, count = unpack_from("<II", b, 196)
    require(count == s["symbols"] and 0 <= out - sym - 18*count - strings < 512, "COFF end")
    segments = []
    for i, expected in enumerate(layout.SECTIONS):
        name, length, rva = unpack_from("<8sII", b, 448+40*i)
        require(name.rstrip(b"\0") == expected, "wrong section")
        segments.append(range(rva, rva+length))
    previous = None
    pos = 1088
    selected = total = 0
    for _ in range(objects):
        f, p, length = unpack_from("<III", b, pos)
        require(f < 48 and length <= 65535 and (previous is None or (f, p) > previous),
                "wrong member order")
        previous = (f, p)
        pos += 12
        total += length
        selected += sum(bool(x) for x in unpack_from("<" + str(length) + "I", b, pos))
        pos += length * 4
    require(pos == table and (total, selected) == (s["allSections"], s["selected"]), "sections")
    synthetic = 0
    for _ in range(count):
        i, ordinal, offset = unpack_from("<III", b, pos)
        pos += 12
        require(not offset or 4 <= offset < strings, "bad name offset")
        if i == 0xffffffff:
            require(0 < ordinal < 512 and b[pos+10+ordinal] == 0, "synthetic name")
            pos += 11 + ordinal
            synthetic += 1
        else:
            require(i < objects and ordinal < 524288, "symbol outside member table")
    require(synthetic == s["synthetic"] and pos == meta, "symbol stream")
    total = 0
    for _ in range(regions):
        rva, length = unpack_from("<II", b, pos)
        require(any(rva in part and rva + length - 1 in part for part in segments[1:3]),
                "metadata outside read-only regions")
        pos += 8 + length
        total += length
    require(total == s["metadata"] and pos == jumps and jumps + 8*thunks == len(b), "metadata")
    iat, size = unpack_from("<II", b, 64 + 120 + 136 + 12*8)
    for j in range(thunks):
        source, dest = unpack_from("<II", b, jumps+8*j)
        require(source in segments[0] and source + 5 in segments[0] and
                dest % 8 == 0 and iat <= dest < iat + size, "thunk")
    print(profile["program"], objects, "members,", selected, "selected sections")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layouts", type=Path, help="directory of nine .layout files")
    parser.add_argument("--kit", type=Path, help="fresh in-process Lean-Rebuild directory")
    args = parser.parse_args()
    profiles = check_profile()
    test_primitives()
    if args.kit:
        files = kit.verify(args.kit.resolve(strict=True))
        require({k for k in files if k.lower().endswith((".dll", ".exe"))} ==
                {kit.EXE, "bin/lean-pack.exe"} and len(files) == 12417, "wrong kit contents")
    for folder in (args.layouts, args.kit / "Plan" if args.kit else None):
        if folder:
            for name, profile in profiles.items():
                verify_layout(folder / (name + ".layout"), profile)


if __name__ == "__main__":
    main()
