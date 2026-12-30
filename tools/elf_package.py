#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Combine a verified Linux source export with self-hosted Windows seed tools."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"windows"))
sys.path.insert(0, str(ROOT/"linux"))
import audit
from elf_build import rows, ALIASES, check

NAME = "LeanAsm-ELF-Build"


def sha(b):
    return sha256(b).hexdigest()


def dos(text):
    return text.replace("\r", "").replace("\n", "\r\n").encode()


def path(name):
    check(re.fullmatch("[A-Za-z0-9._/-]+", name) and ".." not in name
          and not name.startswith("/") and "//" not in name, name)
    return name


def windows(name):
    return name.replace("/", "\\")


def load(a, d):
    files = {}
    objects, plan = rows()
    manifest = (a.linux/"ELF.sha256").read_bytes()
    files["ELF.sha256"] = manifest
    for line in manifest.decode("ascii").splitlines():
        h, name = line.split("  ")
        b = (a.linux/path(name)).read_bytes()
        check(name not in files and sha(b) == h, name)
        files[name] = b
    check(files["Expected/Plan.txt"] == (ROOT/"linux/elf-plan.txt").read_bytes(), "plan")
    check(files["Linux.sh"] == (ROOT/"linux/rebuild-elf.sh").read_bytes(), "test driver")
    check(files["Expected/Aliases.txt"].decode().splitlines() == list(ALIASES), "aliases")
    for name in objects:
        check(files["Sources/ELF/"+name[:-2]+".s"].startswith(b".image64 ELF\n"), name)
    elf, wins, links, out = [], [], [], {}
    for line in files["Expected/Objects.txt"].decode().splitlines():
        h, name = line.split()
        out[name] = h
        elf.append(f"{windows(name[:-2])} {h}\n")
    check(list(out) == objects, "object order")
    commands = files["Expected/Links.txt"].decode().splitlines()
    check(len(commands) == len(plan), "program count")
    for line, row in zip(commands, plan):
        name, h, entry, *args = line.split()
        check((name, entry, args) == row, name)
        out[name] = h
        if name.split("/")[-1] in ("lean-assemble-scalar", "lean-object-scalar", "lean-link-elf"):
            check(sha(files["Linux/"+name.split("/")[-1]]) == h, name)
    for alias in ALIASES:
        out["Aliases/"+alias] = out["bin/elan"]
    files["Expected/ELF.txt"] = dos("".join(elf))
    src = a.win/"Sources"
    files["Sources/Windows/OBJECTS.txt"] = dos((src/"OBJECTS.txt").read_text())
    for line in files["Sources/Windows/OBJECTS.txt"].decode().splitlines():
        k, h = line.split()
        path(k)
        check(sha((a.win/"Native"/(k+".o")).read_bytes()) == h, k)
        out["Win/"+k+".o"] = h
        b = (src/(k+".s")).read_bytes()
        check(b.startswith(b".image64 COFF\n"), k)
        files["Sources/Windows/"+k+".s"] = b
    for line in (src/"IMAGES.txt").read_text().splitlines():
        name, h, *inputs = line.split()
        path(name)
        b = (a.win/"Native"/name).read_bytes()
        check(sha(b) == h and b == (a.win/name).read_bytes(), name)
        out["Win/"+name] = h
        files["Windows/"+name] = b
        args = ["Win\\"+path(x)+".o" for x in inputs]
        links.append(" ".join([name, h, *args]) + "\n")
    for name, h in sorted(out.items()):
        check(re.fullmatch("[0-9a-f]{64}", h), name)
        wins.append(windows(path(name))+" "+h+"\n")
    check(len(wins) == 236 and len(links) == 5, "expected 236 outputs")
    files["Expected/Tools.txt"] = dos("".join(links))
    files["Expected/Windows.txt"] = dos("".join(wins))
    files["Win7-Test.cmd"] = dos((ROOT/"windows/rebuild_elf.cmd").read_text(encoding="ascii"))
    files["README.txt"] = b"\xef\xbb\xbf"+dos((ROOT/"tests/elf/Start.txt").read_text(encoding="utf-8"))
    for k, b in files.items():
        path(k)
        check(bool(b), k)
        if k.endswith(".exe"):
            (d/Path(k).name).write_bytes(b)
    report = audit.audit(d)
    check(report.count("\nPASS\t") == 5, "expected five PE files")
    files["Win7-PE.txt"] = dos(report)
    files["SHA256SUMS.txt"] = "".join(sha(v)+"  "+k+"\n" for k, v in sorted(files.items())).encode()
    return files


def pack(files, output):
    with zipfile.ZipFile(output, "x") as z:
        for k, data in sorted(files.items()):
            entry = zipfile.ZipInfo(NAME+"/"+k)
            entry.create_system = 3
            mode = 0o100755 if k.endswith((".sh",".exe")) or k.startswith("Linux/lean-") else 0o100644
            entry.external_attr = mode << 16
            z.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=5)
    with zipfile.ZipFile(output) as z:
        check(len(z.infolist()) == len(files), "wrong file count")
        for k, b in files.items():
            check(z.read(NAME+"/"+k) == b, k)
    print("Verified", len(files), "files", output.stat().st_size, "bytes", sha(output.read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("linux", "win", "out"):
        p.add_argument("--"+key, type=Path, required=True)
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        pack(load(args, Path(tmp)), args.out)
