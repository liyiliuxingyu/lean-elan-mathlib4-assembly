#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Make the AMD64 COFF/ELF inspector and offline Windows 7 / Linux checks."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent.parent
TEST = ROOT / "tests/fieldview"
PINS = json.loads((TEST / "samples.json").read_bytes())


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def build(cmove, windows, linux, drivers, output):
    contents = {}
    modes = {}

    def add(k, p, source=None, mode=0o100644):
        if k in contents:
            raise ValueError(k)
        raw = p.read_bytes()
        if digest(raw) != PINS[source or k]:
            raise ValueError("unexpected input " + k)
        contents[k] = raw
        modes[k] = mode

    for k in PINS:
        if k == "LICENSE" or k.startswith("LICENSES/"):
            add(k, cmove / k)
    for k in ["Windows/lean-fields.exe", "Windows/lean-link.exe", "Windows/VerifyAssembly.exe",
              "Linux/lean-fields", "Linux/lean-link-elf"]:
        add(k, cmove / k, mode=0o100755)
    samples = []
    for target, viewer in [("Windows", windows), ("Linux", linux)]:
        for short in ["fieldview.s", "inflate.s", "sha256.s"]:
            add(target + "/" + short, viewer / short)
        for key in ["Basic", "Main", "Modified"]:
            k = target + "/" + key
            add(k + ".s", cmove / (k + ".s"))
            samples.append(" ".join([target, key, PINS[k + ".o"], PINS[k + ".txt"]]))
    for name in ["LeanFieldInspect.exe", "lean-fieldview.exe"]:
        add("Ready/" + name, drivers / "bin" / name, "Windows/" + name, 0o100755)
    add("Windows/LeanFieldInspect.s", drivers / "obj/LeanFieldInspect.s")
    add("Windows/link.s", drivers / "obj/link.field.s", "Windows/link.field.s")
    if (drivers / "obj/hash.field.s").read_bytes() != contents["Windows/sha256.s"]:
        raise ValueError("the two hash objects should be identical")
    original = contents["Windows/Basic.s"]
    before = b".coff64 8664 0024 00000000 "
    if original.count(before) != 1:
        raise ValueError("bad Basic header")
    contents["Windows/Timestamp.s"] = original.replace(before, before[:-2] + b"1 ")
    contents["Samples.txt"] = ("\n".join(samples) + "\n").encode()
    for name in ["Win7-Test.cmd", "Inspect-File.cmd", "Linux.sh", "Inspect.txt"]:
        s = (TEST / name).read_text(encoding="utf8")
        if name.endswith(".cmd"):
            contents[name] = s.replace("\n", "\r\n").encode("ascii")
        elif name.endswith(".sh"):
            contents[name] = s.encode()
        else:
            contents["README.txt"] = s.replace("\n", "\r\n").encode("utf-8-sig")
    inventory = "".join(digest(b) + "  " + k + "\n" for k, b in sorted(contents.items()))
    contents["SHA256SUMS.txt"] = inventory.encode()
    prefix = "LeanAsm-Field-Inspect/"
    with zipfile.ZipFile(output, "x") as z:
        for k, data in sorted(contents.items()):
            f = zipfile.ZipInfo(prefix + k, (2026, 1, 1, 0, 0, 0))
            f.create_system = 3
            f.external_attr = modes.get(k, 0o100755 if k.endswith((".sh", ".cmd")) else 0o100644) << 16
            z.writestr(f, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    print("PASS", len(contents), digest(output.read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ["cmove", "windows", "linux", "drivers", "output"]:
        p.add_argument(key, type=Path)
    a = p.parse_args()
    build(a.cmove, a.windows, a.linux, a.drivers, a.output)
