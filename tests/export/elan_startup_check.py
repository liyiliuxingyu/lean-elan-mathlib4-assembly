#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Optional checks of Elan's source-only link set and its final output."""
import argparse
from collections import Counter
import json
from pathlib import Path
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "windows"))
from elan_kit import tools
from elan_pack import REFERENCE
from elan_startup import catalog, check, expected, verify_output
from rebuild_sdk import digest, hash_path, require
from decoder_sections import sections


def verify(source=None, result=None, tests=None, stream=None):
    meta = catalog()
    ref = json.loads(REFERENCE.read_bytes())
    outputs = expected(meta)
    require(Counter(Path(k).suffix for k in outputs) ==
            {".rlib": 160, ".a": 9, ".o": 8, ".rsp": 1}, "startup counts")
    require(sum(k.startswith("bin/") for k in tools()) == 5, "linker or DLL set changed")
    require(meta["executable"] in (ROOT / "windows/Build-Elan.cmd").read_text("ascii"),
            "different executable expected by launcher")
    print("Elan GNU ld profile, 178 outputs and linker tool table verified")
    if source:
        source = source.resolve(strict=True)
        check(source)
        plan = (source / "ELAN.tsv").read_bytes()
        require(digest(plan) in (ROOT / "lean4/pack-elan.inc").read_text("ascii"), "unsupported plan")
        require(Counter(row[:1] for row in plan.splitlines()) ==
                {b"G": 148, b"C": 12, b"I": 9, b"O": 8, b"M": 779, b"R": 1}, "wrong row counts")
    if result:
        result = result.resolve(strict=True)
        verify_output(result)
        startup = {x["name"]: x for x in meta["units"]}
        counts = Counter()
        data = bytearray()
        from elan_imports import read_archive
        for name in meta["files"]:
            content = (result / "lib" / name).read_bytes()
            if name.endswith(".a"):
                entries = read_archive(content)[0]
                require([x[0] for x in entries[:2]] == ["/", "//"], "GNU library headers")
                members = [(name + "/" + n, b) for n, _, b in entries[2:]]
            else:
                members = [(name, content)]
            for key, obj in members:
                item = startup.pop(key)
                require(digest(obj) == item["object"], "changed member " + key)
                for offset, size in sections(obj, "windows"):
                    if not size:
                        continue
                    # This object starts with two labelled binary64 constants.
                    if key.endswith("-log2l.o"):
                        require(obj[offset:offset+16] == pack("<dd", 1.0, 0.29)
                                and obj[offset+16:offset+22] == b"\xdd\x05\xea\xff\xff\xff",
                                "unexpected log2l constants")
                        counts["quad_bytes"] += 16
                        offset += 16
                        size -= 16
                    data.extend(pack("<I", size) + obj[offset:offset+size])
                    counts.update(sections=1, code_bytes=size)
        require(not startup and all(counts[k] == meta[k] for k in ("sections", "code_bytes", "quad_bytes")),
                "missing startup member or code")
        if stream:
            with stream.open("xb") as output:
                output.write(data)
        print("176 startup objects checked independently", dict(counts))
    if tests:
        require(hash_path(result / "elan.exe") == ref["executable"] and hash_path(tests) == ref["tests"],
                "Elan CLI results changed")
        print("28 offline CLI and proxy tests matched the reference")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "result", "tests", "stream"):
        ap.add_argument("--" + key, type=Path)
    args = ap.parse_args()
    if (args.tests or args.stream) and not args.result:
        ap.error("use --result with --stream or --tests")
    verify(**vars(args))
