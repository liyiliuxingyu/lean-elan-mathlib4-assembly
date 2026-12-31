#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Make a reproducible, offline two-host experiment from verified field listings."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tests/fieldlink/branch"
NAME = "LeanAsm-CMove"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inputs(test, slice_kit, verifier):
    result = {}

    def add(key, data, pin=None):
        require(key not in result and (pin is None or sha(data) == pin), key)
        require(not key.startswith("/") and ".." not in key and "\\" not in key, key)
        result[key] = data

    for key in ("delta.json", "Flip.cmd", "Flip.sh", "README.txt"):
        b = (SOURCE / key).read_bytes().replace(b"\r\n", b"\n")
        add(key, b.replace(b"\n", b"\r\n") if key.endswith(".cmd") else b)
    spec = json.loads(result["delta.json"])
    for key, pin in spec["tools"].items():
        p = (slice_kit if "lean-slice" in key else test) / key
        add(key, (verifier if "VerifyAssembly" in key else p).read_bytes(), pin)
    for target, plan in spec["targets"].items():
        data = (test / "Sample" / target / "src/Mathlib.Data.Bool.Basic.s").read_bytes()
        old = b"%08x\tcmove\teax, edx\n" % (plan["deltas"][0] - 1)
        require(data.count(old) == 1, "expected one conditional move at the selected offset")
        texts = {"Basic.s": data, "Modified.s": data.replace(old, old.replace(b"cmove", b"cmovne"))}
        for item, pin in plan["files"].items():
            key = target + "/" + item
            body = texts[item] if item in texts else (SOURCE / key).read_bytes().replace(b"\r\n", b"\n")
            add(key, body, pin)
    add("LICENSE", (ROOT / "LICENSE").read_bytes().replace(b"\r\n", b"\n"))
    licenses = json.loads((ROOT / "windows/lean-rebuild.json").read_bytes())["licenses"]
    for key, pin in licenses.items():
        if key.startswith(("LICENSES/LeanAsm/", "LICENSES/modules/mathlib/", "LICENSES/modules/sdk/")):
            add(key, (test / key).read_bytes(), pin)
    require(any("mathlib" in k for k in result), "missing license")
    add("SHA256SUMS.txt", "".join(f"{sha(b)}  {k}\n" for k, b in sorted(result.items())).encode())
    return result


def package(test, slice_kit, verifier, output):
    data = inputs(test, slice_kit, verifier)
    with zipfile.ZipFile(output, "x") as z:
        for key, body in sorted(data.items()):
            info = zipfile.ZipInfo(NAME + "/" + key)
            info.create_system = 3
            info.external_attr = (0o100755 if key.endswith(".sh") or key.startswith("Linux/lean-")
                                  else 0o100644) << 16
            z.writestr(info, body, zipfile.ZIP_DEFLATED, 9)
    with zipfile.ZipFile(output) as z:
        require(len(z.namelist()) == len(data), "file count")
        for key, body in data.items():
            require(z.read(NAME + "/" + key) == body, key)
    print("PASS", len(data), output.stat().st_size, sha(output.read_bytes()))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for arg in ("test", "slice_kit", "verifier", "output"):
        ap.add_argument(arg, type=Path)
    package(**vars(ap.parse_args()))
