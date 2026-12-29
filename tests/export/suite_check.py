#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise the suite reader, optionally comparing the two reviewed Windows kits."""
import argparse
import io
from pathlib import Path
import sys
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "windows"))
import suite as s
import elan_rebuild as elan
from combined import Archive, FOLDER, LIST, PORTABLE, desktop_tools, manifest
from rebuild_sdk import digest, require


def refuses(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("expected a rejected input")


def probes():
    for name in ("../a", "bad//file", "x/COM1.txt", "x/a.", "x\\y", "c:/app", "x/file:stream"):
        refuses(s.add, {}, name, b"")
    refuses(s.add, {"dup": b"a"}, "dup", b"b")
    original = {PORTABLE + k: h for k, h in elan.TOOLS.items()}
    require(desktop_tools(original, elan.TOOLS), "legacy desktop")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "probe.zip"
        with zipfile.ZipFile(p, "x") as z:
            archive = Archive(z)
            archive.add("Demo/a", io.BytesIO(b"input"))
            refuses(archive.add, "demo/A", io.BytesIO(b"other"))
        expected = {"Demo/a": digest(b"input")}
        require(s.verify_portable(p, expected) == digest(p.read_bytes()), "readback")
        refuses(s.verify_portable, p, {"Demo/a": digest(b"replacement")})
        refuses(s.verify_portable, p, {})
        refuses(s.checked, p.parent, (p.name, "0" * 64))
        refuses(s.package, p.parent, p.parent, False, p)
        require(s.verify_portable(p, expected) == digest(p.read_bytes()), "overwritten ZIP")
    print("PASS - invalid paths, collisions, digests and existing output")


def subpackage(files, prefix, count):
    local = {k[len(prefix):]: v for k, v in files.items() if k.startswith(prefix)}
    require(len(local) == count and LIST in local, "incomplete component " + prefix)
    sums = "".join(f"{digest(v)}  {k}\n" for k, v in sorted(local.items()) if k != LIST)
    require(local[LIST] == sums.encode(), "component manifest " + prefix)
    return local


def small(path):
    with zipfile.ZipFile(path) as z:
        entries = z.infolist()
        require(len(entries) == 435 and sum(i.file_size for i in entries) < 64 << 20, "portable size")
        data = {}
        for info in entries:
            require(info.filename.startswith(FOLDER) and info.filename == info.orig_filename, "root")
            s.add(data, info.filename[len(FOLDER):], z.read(info))
        require(len({k.casefold() for k in data}) == len(data), "Windows collision")
    sums = "".join(f"{digest(v)}  {k}\n" for k, v in sorted(data.items()) if k != LIST).encode()
    require(data[LIST] == sums, "portable manifest")
    require(data["Win7-PE.txt"].count(b"\nPASS\t") == 44, "PE report")
    for name in ("Win7-Test.cmd", "Test-Mathlib.cmd", "Test-UInt64.cmd"):
        require(data[name] == s.script(name), "script " + name)
    sample = subpackage(data, "LeanAsm-Examples/", 52)
    require(sample["bin/lean-v5-check.exe"] == data[PORTABLE + "bin/lean-v5-check.exe"], "checker")
    require(sample["reports/Shared.tsv"].splitlines()[-1] == b"module\t13\t13\t0\t0", "stale Shared")
    require(sample["reports/Scoped.tsv"].splitlines()[-1] == b"module\t11\t9\t2\t0", "stale Scoped")
    src = s.HERE.parents[1] / "tests"
    require(sample["Test-Examples.cmd"] == (src / "v5/Test-Examples.cmd")
            .read_text(encoding="ascii").replace("\n", "\r\n").encode(), "sample runner")
    lab = subpackage(data, "LeanAsm-Window/", 25)
    require(lab["Windows/lean.exe"] == data[PORTABLE + "bin/lean.exe"], "interval compiler")
    require(lab["WindowMain.lean"].startswith(lab["Window.lean"]), "different definitions")
    require(lab["Windows/Window.s"].rstrip() in lab["Index.html"], "assembly trace")
    require(lab["Windows/Window.o"][:2] == b"\x64\x86" and
            lab["Linux/Window.o"][:6] == b"\x7fELF\x02\x01", "interval objects")
    require(b"listing only" in lab["Official/Program.disasm.txt"][:150] and
            b"listing only" not in lab["Official/Program.s"][:150], "listing versus source")
    for name in ("Test-Window.cmd", "Test-Window-Full.cmd", "Test-Window.sh"):
        require(lab[name].replace(b"\r\n", b"\n") ==
                (src / "uint64/window" / name).read_bytes().replace(b"\r\n", b"\n"), name)
    cases = lab["Cases.tsv"].decode("ascii").splitlines()
    require(len(cases) == 33 and cases[0] == "x\tlo\thi\tresult", "interval cases")
    expected = []
    for row in cases[1:]:
        x, lo, hi, result = map(int, row.split("\t"))
        require(all(0 <= v < 1 << 64 for v in (x, lo, hi)), "range")
        require(result == int(lo <= x < hi or (hi < lo and (lo <= x or x < hi))), row)
        expected.append(str(result)+"\n")
    require(lab["Expected.txt"] == "".join(expected).encode("ascii"), "interval results")
    require(not any(k.startswith("Proof-Lab/") for k in data), "full experiment in portable package")
    require(data["README.txt"] == s.script("Portable.txt"), "portable instructions")
    for system in s.MODULES:
        for name in ("Code.s", "Module.o", "Listing.txt"):
            require(data["Mathlib.Data.UInt/" + system + "/" + name], "missing example")
    files = {k: digest(v) for k, v in data.items()}
    require(desktop_tools(files, elan.TOOLS), "reviewed desktop")
    for name in elan.TOOLS:
        bad = {**files, PORTABLE + name: "0" * 64}
        require(not desktop_tools(bad, elan.TOOLS), "changed assembly tool " + name)
    with path.open("rb") as fp:
        print("PASS - 435 portable files", s.c.transfer(fp))
    return data


def large(path, data, reserve):
    with zipfile.ZipFile(path) as z:
        files = manifest(z)
        for name in ("Compare-Routes.cmd", "Test-All.cmd"):
            require(files[name] == digest(s.script(name)), "script " + name)
        require(files["README.txt"] == digest(s.script("Full.txt")), "full instructions")
        lab = {k: z.read(FOLDER + k) for k in files if k.startswith("Proof-Lab/")}
        payload = subpackage(lab, "Proof-Lab/", 18)
        require(payload["Evidence/Left.olean"] != payload["Evidence/Right.olean"], "proof pair")
        require(payload["Evidence/Direct.obj"] == payload["Evidence/Program.o"], "round trip")
        for name in ("Left.lean", "Right.lean", "Invalid.lean", "Test-Erasure.cmd"):
            require(payload[name].replace(b"\r\n", b"\n") ==
                    (s.HERE.parent / "proof-lab" / name).read_bytes().replace(b"\r\n", b"\n"), name)
        print("PASS - proof experiment and both module versions")
        if data:
            for k, body in data.items():
                if k == LIST:
                    continue
                if k == "README.txt":
                    k = "Portable.txt"
                if k == "Win7-PE.txt":
                    body = body.replace(b"in this folder", b"in the portable components")
                require(files[k] == digest(body), "different component " + k)
            print("PASS - all 434 shared files including the portable guide and PE report")
        for k in ("lean-assemble.exe", "lean-v5-check.exe", "lean-object.exe"):
            require(files[s.c.BUILDER + k] == files[PORTABLE + "bin/" + k], "builder " + k)
    s.c.check(path, files, reserve_mib=reserve)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--portable", type=Path)
    p.add_argument("--full", type=Path)
    p.add_argument("--reserve-mib", type=int, default=0)
    a = p.parse_args()
    probes()
    current = small(a.portable) if a.portable else None
    if a.full:
        large(a.full, current, a.reserve_mib)
