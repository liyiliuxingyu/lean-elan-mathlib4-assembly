#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise the development layout equations and the shipping x86-64 tool."""
import argparse
from collections import Counter
import hashlib
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "linux"))
import pie_layout as p

RESULT = "ee78e629e91746c22207b4ca0e4eba20f341fed4dc6ab631ba5db9cb3b1ab987"
MAP = "2952ed8d2260b5037494bca8c3d7a4fd80e42f6b571f00567d7b3cfc2105726d"


def check(ok, label):
    if not ok:
        raise RuntimeError(label)


def rejected(func, *args):
    try:
        func(*args)
    except ValueError:
        return
    raise RuntimeError("unexpected success " + func.__name__)


def equations():
    # The two references to 'expected' use independent bindings for the
    # data address and its GOT slot. Binding the ADD to the data is wrong.
    bindings = bytearray(struct.pack("<I", p.SENTINEL) * 16)
    stats = Counter()
    examples = [
        (0x137a, "e800000000", "e8a1000000", [(1, 3, 4, -4)]),
        (0x1398, "488b0500000000", "488d05b1efffff", [(3, 4, 42, -4)]),
        (0x13a1, "48031d00000000", "48031df8110000", [(3, 4, 42, -4)]),
        (0x13b2, "443b2d00000000", "443b2d97efffff", [(3, 4, 2, -4)]),
        (0x13bb, "66488d3d00000000666648e800000000", "64488b042500000000488d80fcffffff",
         [(4, 5, 19, -4), (12, 6, 4, -4)]),
        (0x13ce, "488d3d00000000e800000000", "66666664488b042500000000",
         [(3, 5, 20, -4), (8, 6, 4, -4)]),
        (0x13da, "443ba800000000", "443ba8fcffffff", [(3, 5, 21, 0)]),
        (0x13e8, "488d3500000000", "488d3549efffff", [(3, 1, 2, -4)]),
        (0x13f4, "e800000000", "e867000000", [(1, 7, 4, -4)]),
    ]
    for va, before, after, rows in examples:
        rel = b"".join(p.RELA.pack(off, sym << 32 | kind, delta) for off, sym, kind, delta in rows)
        p.bind_text(bytes.fromhex(before), 0, bytes.fromhex(after), 0, va,
                    len(before) // 2, rel, bindings, stats)
    for n, direct, got in [(1, 0x338, p.SENTINEL), (3, 0x1420, p.SENTINEL),
                           (4, 0x350, 0x25a0), (5, 0xfffffffc, p.SENTINEL), (7, 0x1460, p.SENTINEL)]:
        check(p.SYMBOL.unpack_from(bindings, n * 8) == (direct, got), ("binding", n))
    check(stats == Counter({2: 2, 4: 4, 19: 1, 20: 1, 21: 1, 42: 2, "relaxed": 1}), stats)
    rejected(p.bind, bindings, 4, 0x25a0)
    rejected(p.bind, bindings, 8, 0)
    rejected(p.bind, bindings, 7, -0x80000000)
    rejected(p.bind_text, b"1234", 0, b"1235", 0, 0, 4, b"", bindings, stats)
    rejected(p.bind_text, b"1234", 0, b"1234", 0, 0, 4, p.RELA.pack(0, 99, 0), bindings, stats)
    code = p.make_plt((0, 0, 0, 0x1450, 0, 32), (0, 0, 0, 0x25a8, 0, 32))
    check(code.hex() == "ff355a110000ff255c1100000f1f4000ff255a1100006800000000e9e0ffffff", "PLT")
    rejected(p.make_plt, (0, 0, 0, 0, 0, 33), (0, 0, 0, 0, 0, 32))
    print("PASS - 11 relocations, independent GOT and direct addresses, TLS pairs and PLT")


def run(folder, tool, *argv, rc=0):
    result = subprocess.run([tool, *argv], cwd=folder, stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=180)
    check(result.returncode == rc, (argv, result.returncode, result.stderr[:256]))
    return result.stdout + result.stderr


def native(tool, kit, assembler, builder):
    with tempfile.TemporaryDirectory() as tmp:
        cwd = Path(tmp)
        check(b"Usage:" in run(cwd, tool, "--help"), "help")
        false_map = cwd / "Changed.layout"
        false_map.write_bytes(b"LP64MAP1" + bytes(4112))
        run(cwd, tool, false_map, "result", "1", "2", "3", rc=1)
        check(not (cwd / "result").exists(), "unrecognized profile")
        print("PASS - usage and unknown layout refused without output")
        if kit is None:
            return
        layout = kit / "Demo/xor3.layout"
        check(p.hash_path(layout).hex() == MAP, "demo layout")
        run(cwd, builder, kit / "Sample/Linux", "Box")
        for k in ("Entry", "Data"):
            run(cwd, assembler, kit / ("Demo/" + k + ".s"), k + ".o")
        args = ["Entry.o", "Data.o", "Box/libLeanAsm.a"]
        run(cwd, tool, layout, "result", *args)
        run(cwd, tool, layout, "result", *args, rc=1)
        image = (cwd / "result").read_bytes()
        check(hashlib.sha256(image).hexdigest() == RESULT, "output")
        run(cwd, tool, layout, "wrong", args[1], args[0], args[2], rc=1)
        for idx, name in enumerate([layout, *args]):
            changed = bytearray((cwd / name).read_bytes())
            changed[-1] ^= 1
            (cwd / "altered").write_bytes(changed)
            order = [layout, *args]
            order[idx] = "altered"
            run(cwd, tool, order[0], "wrong", *order[1:], rc=1)
        check(not (cwd / "wrong").exists() and (cwd / "result").read_bytes() == image,
              "refusal changed files")
        print("PASS - exact Mathlib sample, three input mutations, changed map, order and occupied output")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--linker", required=True, type=Path)
    ap.add_argument("--kit", type=Path, help="unpacked LeanAsm-PIE or LeanAsm-PIE-Build")
    ap.add_argument("--assembler", type=Path)
    ap.add_argument("--builder", type=Path)
    a = ap.parse_args()
    if a.kit and (not a.assembler or not a.builder):
        ap.error("--kit requires --assembler and --builder")
    equations()
    native(*(v.resolve(strict=True) if v else None for v in (a.linker, a.kit, a.assembler, a.builder)))
