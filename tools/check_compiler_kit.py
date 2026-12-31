#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Stage a Linux x64 compiler/replay test from the two earlier verified kits."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "tests/fieldview/compiler"
PINS = json.loads((SAMPLES / "pins.json").read_bytes())


def digest(raw):
    return sha256(raw).hexdigest()


def build(full, viewer, headers, output):
    body = {}

    def put(name, path, expected=None):
        data = path.read_bytes()
        if digest(data) != (expected or PINS[name]) or body.get(name, data) != data:
            raise ValueError(name)
        body[name] = data

    put("Cases.sha256", full / "Cases.sha256")
    for line in body["Cases.sha256"].decode().splitlines():
        h, k = line.split("  ")
        put(k, full / k, h)
    put("LICENSE", full / "LICENSE")
    for seed in ["lean-fields", "lean-link-elf"]:
        put("Seeds/" + seed, full / "Linux" / seed)
    for key in ["fieldview.s", "inflate.s", "sha256.s"]:
        put("Viewer/" + key, viewer / key)
    for key in ["lean.h", "lean_libuv.h", "config.h", "version.h"]:
        put("Store/include/lean/" + key, headers / key)
    put("GCC.tsv", SAMPLES / "GCC.tsv")
    for name in ["Check.sh", "Setup.json", "README.txt"]:
        body[name] = (SAMPLES / name).read_text(encoding="utf8").encode()
    body["SHA256SUMS.txt"] = "".join(digest(b) + "  " + k + "\n" for k, b in sorted(body.items())).encode()
    with zipfile.ZipFile(output, "x") as z:
        for k, data in sorted(body.items()):
            entry = zipfile.ZipInfo("LeanAsm-Linux-Compiler-Check/" + k, (2026, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (0o100755 if k.startswith("Seeds/") or k.endswith(".sh")
                                   else 0o100644) << 16
            z.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    print("PASS", len(body), digest(output.read_bytes()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ["full", "viewer", "headers", "output"]:
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    build(args.full, args.viewer, args.headers, args.output)
