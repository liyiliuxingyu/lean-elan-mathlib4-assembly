#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the same 160 COFF round trips with Windows or Linux tools. Never execute generated code."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import tempfile


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def invoke(*args, status=0):
    p = subprocess.run(args, input=b"", capture_output=True, timeout=600)
    require(p.returncode == status, (args, p.returncode, p.stdout[:110], p.stderr[:140]))
    return p.stdout


def check(args, work):
    reader, assembler = args.reader.resolve(strict=True), args.assembler.resolve(strict=True)
    lines = (args.kit / "OBJECTS.tsv").read_text("ascii").splitlines()
    require(len(lines) == 161 and lines[0] ==
            "stem\tobject_sha256\tsource_sha256\tobject_bytes\tsource_bytes\tlines", "manifest")
    previous = {"lean4-uint64-compiler", "u64-raw", "u64-bundle"}
    total, srclen, rows = 0, 0, 0
    stems = set()
    for i, row in enumerate(lines[1:], 1):
        stem, oh, sh, olen, slen, count = row.split("\t")
        require(re.fullmatch("[a-zA-Z0-9_-]{1,90}", stem) and stem.lower() not in stems, stem)
        stems.add(stem.lower())
        src = args.kit / "Sources" / (stem + ".s")
        text = src.read_bytes()
        require(sha256(text).hexdigest() == sh and text.startswith(b".image64 COFF\n")
                and text.count(b"\n") == int(count) and len(text) == int(slen)
                and b"\t.byte" not in text, stem)
        dest = work / (stem + ".o")
        invoke(assembler, src, dest)
        obj = dest.read_bytes()
        require(len(obj) == int(olen) and sha256(obj).hexdigest() == oh, stem)
        require(invoke(reader, "--image", dest, "-") == text, stem)
        if args.objects:
            require(obj == (args.objects / dest.name).read_bytes(), stem)
        if args.previous:
            old = args.previous / dest.name
            before = old.read_bytes()
            recovered = invoke(reader, "--image", old, "-")
            path = work / (stem + ".old.s")
            path.write_bytes(recovered)
            rebuilt = work / (stem + ".old.o")
            invoke(assembler, path, rebuilt)
            require(rebuilt.read_bytes() == before, stem)
            if stem in previous:
                require(recovered.count(b"\t.byte") == 1, stem)
                changed = work / (stem + ".changed.o")
                # Changing just the COFF timestamp disqualifies the old identity.
                changed.write_bytes(before[:4] + bytes([before[4] ^ 1]) + before[5:])
                require(not invoke(reader, "--image", changed, "-", status=1), stem)
                amended = work / (stem + ".invalid.s")
                require(b"00000000\t.hex 6486040000000000" in recovered, stem)
                amended.write_bytes(recovered.replace(b"\t.hex 6486040000000000",
                                                      b"\t.hex 6486040001000000", 1))
                refused = work / "unexpected.o"
                invoke(assembler, amended, refused, status=1)
                require(not refused.exists(), stem)
        total += len(obj)
        srclen += len(text)
        rows += int(count)
        if i % 40 == 0:
            print(f"Checked {i} COFF files", flush=True)
    require(previous <= stems, "missing branch samples")
    print(f"PASS - 160 COFF files, {total} object bytes, {srclen} assembly bytes, {rows} lines")
    if args.previous:
        print("PASS - 160 previous objects, 3 changed identities refused in both directions")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reader", type=Path)
    parser.add_argument("assembler", type=Path)
    parser.add_argument("kit", type=Path, help="extracted LeanAsm-Self-Rebuild")
    parser.add_argument("--objects", type=Path, help="compare to the complete GNU obj directory")
    parser.add_argument("--previous", type=Path, help="also check the pinned Stage 114 GNU objects")
    parser.add_argument("--scratch", type=Path)
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="assembly rebuild ", dir=options.scratch) as tmp:
        check(options, Path(tmp))
