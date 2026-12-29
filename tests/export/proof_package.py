#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Package the two tested native commands, a pinned report and the upstream notices."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys
import tempfile
import zipfile

from proof_index import CATALOG, require

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "windows"))
import audit  # noqa: E402

NAME = "LeanAsm-Theorems"
WIN = "a398b43acf30677d0fdca6e94433177ba0ae4fab8882e710391a9b9edcfac322"


def digest(data):
    return sha256(data).hexdigest()


def licenses(path):
    with path.open("rb") as f:
        h = sha256()
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
        require(h.hexdigest() == WIN, "expected original Windows module package")
        with zipfile.ZipFile(f) as z:
            base = "LeanAsm-Modules-Windows-x64/"
            result = {n[len(base):]: z.read(n) for n in z.namelist()
                      if n.startswith(base + "LICENSES/")}
    require(len(result) == 15, "missing upstream notices")
    return result


def dos(s):
    return s.replace("\n", "\r\n").encode("ascii")


def package(win, elf, catalog, modules, output):
    files = licenses(modules)
    files["Theorems.tsv"] = catalog.read_bytes()
    require(digest(files["Theorems.tsv"]) == CATALOG, "unrecognized theorem catalog")
    program = elf.read_bytes()
    require(program[:7] == b"\x7fELF\x02\x01\x01" and program[16:20] == b"\x02\0>\0",
            "expected Linux x86-64 executable")
    files["lean-module"] = program
    files["lean-module.exe"] = win.read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "lean-module.exe").write_bytes(files["lean-module.exe"])
        report = audit.audit(Path(tmp))
        require("PASS: 1 binaries, 2 system DLLs, 15 unique imports." in report, "PE audit")
    files["Win7-PE.txt"] = dos(report)
    for key in ("Lookup-Test.cmd", "Find-Theorem.cmd"):
        files[key.replace("Lookup-Test", "Win7-Test")] = dos((ROOT / "windows" / key).read_text("ascii"))
    files["Test-Lookup.sh"] = (ROOT / "linux/Lookup-Test.sh").read_text("ascii").encode("ascii")
    notes = Path(__file__).with_name("Lookup.txt").read_text("utf-8")
    files["README.txt"] = notes.replace("\n", "\r\n").encode("utf-8-sig")
    files["SHA256SUMS.txt"] = "".join(f"{digest(v)}  {k}\n" for k, v in sorted(files.items())).encode()
    executable = {"lean-module", "Test-Lookup.sh"}
    with zipfile.ZipFile(output, "x") as z:
        for key, data in sorted(files.items()):
            info = zipfile.ZipInfo(NAME + "/" + key)
            info.create_system = 3
            info.external_attr = (0o100755 if key in executable else 0o100644) << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(output) as z:
        require(z.namelist() == [NAME + "/" + k for k in sorted(files)], "unexpected members")
        for k, body in files.items():
            info = z.getinfo(NAME + "/" + k)
            require(bool((info.external_attr >> 16) & 0o111) == (k in executable), k)
            require(z.read(info) == body, k)
    print("Verified", len(files), "files", output.stat().st_size, digest(output.read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ["win", "elf", "catalog", "modules", "out"]:
        p.add_argument("--" + arg, type=Path, required=True)
    a = p.parse_args()
    package(a.win, a.elf, a.catalog, a.modules, a.out)
