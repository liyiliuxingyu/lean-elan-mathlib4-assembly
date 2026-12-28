#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify the x64 form table layout and its 4096-entry limit with GAS and Clang."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
import subprocess

ROOT = Path(__file__).resolve().parents[2]
MARKER = b"LeanAsmTestCount"
TABLE = (ROOT / "lean4/amd64-forms.inc").read_text(encoding="ascii")
LIMIT = 4096
WIDTH = 28


def measure(data):
    if data.count(MARKER) != 1:
        raise ValueError("missing form table footer")
    pos = data.index(MARKER)
    rows, size = unpack_from("<II", data, pos + len(MARKER))
    if not 0 < rows < LIMIT or size != rows * WIDTH or size > pos:
        raise ValueError(("inconsistent table layout", rows, size))
    raw = data[pos - size:pos]
    return rows, sha256(raw).hexdigest()


def probe(out, tag, tool):
    def build(extra, expect_error=False):
        text = ".intel_syntax noprefix\n.data\n" + TABLE
        if extra:
            tail = (f".rept {extra}\n    enc_row padding,1,0,0,0,GROUP\n.endr\n"
                    ".Lenc_forms_end:")
            text = text.replace(".Lenc_forms_end:", tail)
        text += ('\n.ascii "LeanAsmTestCount"\n.long .Lenc_form_count\n'
                 '.long .Lenc_forms_end-.Lenc_forms\n')
        obj = out / f"{tag}-{extra}.o"
        process = subprocess.run([*tool, "-I", ROOT, "-o", obj, "-"], input=text.encode("ascii"),
                                 capture_output=True, cwd=out, timeout=600)
        if expect_error:
            if not process.returncode or b"x64 form index is full" not in process.stderr:
                raise ValueError("the 4096th row must fail the capacity check")
            return
        if process.returncode:
            raise ValueError(process.stderr[:800])
        return measure(obj.read_bytes())

    count, digest = build(0)
    if build(LIMIT - count - 1)[0] != LIMIT - 1:
        raise ValueError("wrong count at capacity minus one")
    build(LIMIT - count, expect_error=True)
    print(tag, count, "rows", count * WIDTH, "bytes", digest,
          "accepted 4095 and rejected 4096", flush=True)
    return count, digest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--gas", default="as")
    parser.add_argument("--clang", default="clang")
    args = parser.parse_args()
    directory = args.out.absolute()
    directory.mkdir(parents=True)
    gas = probe(directory, "gas", [args.gas, "--64"])
    clang = probe(directory, "clang", [args.clang, "-cc1as", "-triple",
                                      "x86_64-unknown-linux-gnu", "-filetype", "obj"])
    if gas != clang:
        raise ValueError("different x64 instruction tables")
    print("PASS - identical form table bytes")
