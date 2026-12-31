#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Make the dual-host archive test kit with two seed programs per host."""
from argparse import ArgumentParser
import json
import os
import subprocess
from tempfile import TemporaryDirectory
from pathlib import Path
import zipfile
from repack_package import ROOT, SEEDS, check, digest, file_hash, filename, hashes, verified

TEST = ROOT/"tests/libraries"
NAME = "LeanAsm-Libraries"
PROFILE = "6cf302aa48144ecc36c4ee96ff1f8743df2c25b2c574974e34e8804d3f311167"


def package(a):
    plan = json.loads((TEST/"tools.json").read_bytes())
    inputs = json.loads((ROOT/"windows/lean-rebuild.json").read_bytes())
    spec = verified(a.library/"link-reloc.json", PROFILE)
    details = json.loads(spec)
    table = {}

    def add(k, data, run=False):
        check(k not in table, k)
        info = zipfile.ZipInfo(NAME+"/"+filename(k), (2026, 12, 31, 0, 0, 0))
        info.create_system = 3
        info.external_attr = (0o100755 if run else 0o100644) << 16
        z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
        table[k] = digest(data)

    with zipfile.ZipFile(a.output, "x") as z:
        for f in ["Linux.sh", "Win7-Test.cmd", "tools.json", "README.txt"]:
            data = (TEST/f).read_bytes().replace(b"\r\n", b"\n")
            add(f, data.replace(b"\n", b"\r\n") if f.endswith((".cmd", ".txt")) else data,
                f.endswith(".sh"))
        add("LICENSE", (ROOT/"LICENSE").read_bytes())
        add("link-reloc.json", spec)
        add("MEMBERS.tsv", verified(a.library/"MEMBERS.tsv", details["members_sha256"]))
        for path, h in sorted(inputs["licenses"].items()):
            check(path.startswith("LICENSES/"), path)
            add(path, verified(a.licenses/filename(path[9:]), h))
        objects, programs, links = [], [], []
        host = "Windows" if os.name == "nt" else "Linux"
        command = SEEDS[host][0]
        reloc = (a.tools/host/command).resolve(strict=True)
        check(file_hash(reloc) == plan[host]["programs"][command]["sha256"], "assembler")
        for t in SEEDS:
            folder = a.tools/t
            for k in SEEDS[t]:
                add(t+"/"+k, verified(folder/k, plan[t]["programs"][k]["sha256"]), True)
            for k, row in sorted(plan[t]["objects"].items()):
                if k == "library":
                    obj = ((a.windows if t == "Windows" else a.linux)/"library.o").resolve(strict=True)
                    check(file_hash(obj) == row["object"], obj)
                    with TemporaryDirectory(dir=a.output.resolve().parent) as td:
                        asm = Path(td)/"library.s"
                        subprocess.run([reloc, "dump", obj, asm], check=True, timeout=60,
                                       stdin=subprocess.DEVNULL)
                        text = verified(asm, row["source"])
                else:
                    text = verified(folder/(k+".s"), row["source"])
                add(f"Sources/{t}/{k}.s", text)
                objects.append(f"{t} {k} {row['object']}\n")
            for k, row in sorted(plan[t]["programs"].items()):
                programs.append(f"{t} {k} {row['sha256']} {' '.join(row['units'])}\n")
        for k, row in sorted(details["inputs"].items()):
            name = Path(k).name
            source = row["source"]
            check(source == name+".s", k)
            text = verified(a.library/filename(source), row["source_sha256"])
            add("Library/"+source, text)
            line = f"{row['size']:08x} {inputs['tools'][k]} {name}\n"
            links.append(line)
            if name == "crt2.o":
                add("Example.txt", line.encode())
                old, new = b"REL32\t# __mingw_app_type", b"REL32\t# __mingw_app_typE"
                check(old in text and b".reloc64 COFF" in text, name)
                add("Changed.txt", text.replace(old, new, 1))
                add("Legacy.txt", text.replace(b".reloc64 COFF", b".image64 COFF", 1))
        check(len(links) == 32 and len(objects) == 11 and len(programs) == 8, "kit coverage")
        add("Libraries.txt", "".join(links).encode())
        add("Objects.txt", "".join(objects).encode())
        add("Programs.txt", "".join(programs).encode())
        add("Core.sha256", hashes(table))
        add("SHA256SUMS.txt", hashes(table))
    with zipfile.ZipFile(a.output) as z:
        check(len(table) == len(z.namelist()) == len({k.lower() for k in table}), "duplicate")
        for k, h in table.items():
            check(digest(z.read(NAME+"/"+k)) == h, k)
    print("PASS", len(table), "files", a.output.stat().st_size, file_hash(a.output))


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    for name in ("output", "tools", "windows", "linux", "library", "licenses"):
        ap.add_argument("--"+name, type=Path, required=True)
    package(ap.parse_args())
