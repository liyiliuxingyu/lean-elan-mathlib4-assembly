#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify read-only .olean v5 metadata against a copied nightly installation."""
from argparse import ArgumentParser
from pathlib import Path
import struct
from tempfile import TemporaryDirectory

from check import check, run, ROOT


def verify(out, tc, ml, work):
    query = out / "bin/mathlib-olean.exe"
    checker = out / "bin/lean-cache-check.exe"
    top = ml / ".lake/build/lib/lean/Mathlib.olean"
    defs = top.with_suffix("") / "Data/Set/Defs.olean"
    init = tc / "lib/lean/Init/Core.olean"
    full = work / "Full.olean"
    headers = run(query, "--v5-info", top).stdout
    lines = run(query, "--v5-imports", top).stdout.decode().splitlines()
    imports = [row.split("\t")[1] for row in lines]
    explicit = [row.split("import ", 1)[1].split()[0].replace(".", "/") + ".olean" for row in
                (ml/"Mathlib.lean").read_text(encoding="utf-8").splitlines()
                if row.startswith(("public import ", "public meta import "))]
    check(imports == ["Init.olean", "Init.olean", *explicit], len(imports), len(explicit))
    check(f"imports\t{len(imports)}\n".encode() in headers)
    print(f"Mathlib v5: {len(explicit)} source imports plus two Init records, in order")
    check(run(query, "--v5-info", defs, "Set.ext", "Set").stdout ==
          b"stored-axiom\tSet.ext\nstored-inductive\tSet\n")
    check(run(query, "--v5-info", full, "wordDistance").stdout == b"stored-definition\twordDistance\n")
    check(run(query, "--v5-info", init, "imp_intro").stdout == b"stored-axiom\timp_intro\n")
    check(run(query, "--v5-info", defs, "NoSuchName", status=1).stdout == b"missing\tNoSuchName\n")
    check(run(query, "--v5-imports", full).stdout ==
          b"import\tInit.olean\nimport\tInit.olean\nimport\tMathlib.olean\n")
    for option in ([], ["--term"], ["--replay"]):
        run(query, *option, defs, "Set.ext", status=2)
    run(checker, defs, "Set.ext", status=2)
    with TemporaryDirectory(dir=out) as tmp:
        image = full.read_bytes()
        base, size, root = struct.unpack_from("<QQQ", image, 80)
        pos = root-base
        malformed = [[5, b"\x02"], [6, b"\x01"], [40, b"?"], [88, struct.pack("<Q", size+8)],
                     [96, struct.pack("<Q", base+96)], [96, struct.pack("<Q", base+len(image))],
                     [pos+6, b"\x05"], [pos+8, struct.pack("<Q", base+97)], [pos+64, b"\x02"]]
        path = Path(tmp) / "malformed.olean"
        for offset, raw in malformed:
            path.write_bytes(image[:offset] + raw + image[offset+len(raw):])
            run(query, "--v5-info", path, status=2)
        for length in (0, 95, 96, 103, len(image)-8, len(image)-1):
            path.write_bytes(image[:length])
            run(query, "--v5-info", path, status=2)
    print("Nightly metadata: both builds, imports, lookup, format separation, 15 invalid images rejected")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "build/windows")
    parser.add_argument("--toolchain", type=Path, required=True)
    parser.add_argument("--mathlib", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True, help="compare.py output including Full.olean")
    opts = parser.parse_args()
    verify(opts.out.resolve(), opts.toolchain.resolve(), opts.mathlib.resolve(), opts.work.resolve())
