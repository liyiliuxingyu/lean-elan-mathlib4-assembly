#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Collect the supplied attribution files for the two pinned native rebuilds."""
from argparse import ArgumentParser
from pathlib import Path
import zipfile

from repack_package import check, digest, file_hash, filename, hashes

SOURCES = {
    "Windows": ("LeanAsm-Library", "f2a72f003920698497ac7c201975a131560352dd1cabb5e1ef84f459a8ae5a1e"),
    "Linux": ("LeanAsm-Repack-Linux-x64", "16924ae10e311796243b8f43221498405e13174b0a91df5da0c4f63bb40fa1b4")
}


def collect(windows, linux, output):
    entries = {}
    for target, src in [("Windows", windows), ("Linux", linux)]:
        prefix, pin = SOURCES[target]
        check(file_hash(src) == pin, target)
        with zipfile.ZipFile(src) as z:
            for name in z.namelist():
                check(name.startswith(prefix+"/"), name)
                path = name[len(prefix)+1:]
                if ("LICENSES/" not in path and path not in
                        {"LICENSE", "Lean-LICENSE.txt", "Lean-LICENSES.txt", "Startup/COPYRIGHT"}):
                    continue
                key = target+"/"+filename(path)
                check(key not in entries, key)
                entries[key] = z.read(name)
    check("Linux/Startup/COPYRIGHT" in entries, "Linux startup")
    check("Windows/Inputs/Elan-Rebuild/Elan-Windows-Images/LICENSES/NOTICES.json" in entries, "Elan")
    check(len(entries) == len({k.lower() for k in entries}), "case collision")
    entries["SHA256SUMS.txt"] = hashes({k: digest(v) for k, v in entries.items()})
    with zipfile.ZipFile(output, "x") as z:
        for k, data in sorted(entries.items()):
            info = zipfile.ZipInfo(k, (2026, 12, 31, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    with zipfile.ZipFile(output) as z:
        check(z.namelist() == sorted(entries), "inventory")
        for k, data in entries.items():
            check(z.read(k) == data, k)
    print(len(entries)-1, "attribution files", output.stat().st_size, file_hash(output))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for k in ["windows", "linux", "out"]:
        p.add_argument("--"+k, type=Path, required=True)
    a = p.parse_args()
    collect(a.windows, a.linux, a.out)
