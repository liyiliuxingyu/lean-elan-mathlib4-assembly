#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Assemble the standalone relocation demonstration from independently pinned tools and inputs."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "tests/reloc"
sys.path[:0] = [str(SRC), str(ROOT / "windows")]
from verify import require, verify
import audit

SPEC = json.loads((SRC / "expected.json").read_text("utf-8"))


def hash_bytes(data):
    return sha256(data).hexdigest()


def checked(file, expected):
    data = file.read_bytes()
    require(hash_bytes(data) == expected, str(file))
    return data


def native(tmp, *args):
    env = {k: os.environ[k] for k in ["SystemRoot", "WINDIR", "COMSPEC"] if k in os.environ}
    env.update(PATH=str(Path(env["SystemRoot"]) / "System32"), TEMP=str(tmp), TMP=str(tmp))
    subprocess.run([tmp / "Windows/lean-reloc.exe", *args], cwd=tmp, env=env,
                   stdin=subprocess.DEVNULL, check=True, timeout=180)


def images(tmp, file, pin, text_pin=None):
    obj = checked(file, pin)
    path = tmp / (file.parent.name + "-" + file.name + ".s")
    native(tmp, "dump", file, path)
    data = checked(path, text_pin) if text_pin else path.read_bytes()
    verify(obj, data)
    return data


def package(seed, cases, licenses, tmp):
    files, objects, programs, modules, masks = {}, [], [], [], []
    listings = {}
    (tmp / "Windows").mkdir()
    for target, catalog in SPEC["seeds"].items():
        for name, r in catalog["programs"].items():
            file = target + "/" + name
            payload = checked(seed / file, r["sha256"])
            if target == "Windows":
                (tmp / file).write_bytes(payload)
            files[file] = payload
            programs.append(" ".join([target, name, r["sha256"], *r["units"]]))
    report = audit.audit(tmp / "Windows")
    require("PASS: 5 binaries," in report, "Windows import set")
    files["Win7-Audit.txt"] = report.replace("\n", "\r\n").encode("utf-8-sig")
    for target, catalog in SPEC["seeds"].items():
        for k, r in catalog["objects"].items():
            data = images(tmp, seed / target / (k+".o"), r["object"], r["source"])
            files["Sources/" + target + "/" + k + ".s"] = data
            objects.append(" ".join([target, k, r["object"]]))
    for target, meta in SPEC["example"].items():
        folder = cases / target
        base = "Demo/" + target + "/"
        files[base+"Basic.s"] = images(tmp, folder / "Basic.o", meta["basic"], meta["image"])
        body = checked(folder / "Basic.o", meta["basic"])
        text = images(tmp, folder / "Functions.o", meta["template"])
        t = checked(folder / "Functions.o", meta["template"])
        offsets = []
        for op, part in zip(["Sum", "Carry"], ["Start", "Gap"], strict=True):
            r = meta["functions"][op]
            lo, hi = r["origin"], r["origin"]+r["size"]
            offsets.append(f"{lo:08x}")
            raw = body[r["offset"]:r["offset"]+r["size"]]
            require(raw.hex() == r["code"] and hash_bytes(raw) == r["sha256"], op)
            require(t[lo:hi] == b"\x90" * len(raw), "unfilled template")
            t = t[:lo] + raw + t[hi:]
            first = text.index(b"%08x\t.nops " % lo)
            last = text.index(b"%08x\tud2" % hi, first)
            gap = text[first:last]
            require(gap.count(b"\t.nops 1\n") == len(raw), op)
            files[base + part + ".inc"] = text[:first]
            text = text[last:]
        require(hash_bytes(t) == meta["table"], "complete function object")
        files[base + "End.inc"] = text
        modules.append(" ".join([target, *offsets, meta["basic"], meta["table"]]))
        variants, callers = [], []
        for which in ["Sum", "Carry"]:
            r = meta["apps"][which]
            path = folder / (which + ".o")
            source = images(tmp, path, r["object"], r["source"])
            variants.append(source.splitlines(keepends=True))
            listings[target + which] = source.decode('ascii')
            callers.append(checked(path, r["object"]))
            masks.append(" ".join([target, which, str(r["mask"]), r["object"], r["sha256"]]))
        change = [[i, a, b] for i, (a, b) in enumerate(zip(*callers, strict=True)) if a != b]
        require(change == meta["operands"] and len(change) == 1, "symbol number")
        i, j = [n for n, (a, b) in enumerate(zip(*variants, strict=True)) if a != b]
        for lines, mode in zip(variants, ["Sum", "Carry"], strict=True):
            r = meta["apps"][mode]
            require(lines[i] == (r["note"]+"\n").encode() and
                    lines[j] == (r["relocation"]+"\n").encode(), "changed rows")
            files[base+"Call"+mode+".inc"] = lines[i]
            files[base+"Reloc"+mode+".inc"] = lines[j]
        first = variants[0]
        files[base+"Header.inc"] = b"".join(first[:i])
        files[base+"Middle.inc"] = b"".join(first[i+1:j])
        files[base+"Tail.inc"] = b"".join(first[j+1:])
    for name, rows in (("Objects", objects), ("Programs", programs), ("Modules", modules), ("Masks", masks)):
        files[name+".txt"] = ("\n".join(rows)+"\n").encode("ascii")
    for k, pin in SPEC["notices"].items():
        require(re.fullmatch("[a-zA-Z0-9_/-]+", k), k)
        files["LICENSES/" + k] = checked(licenses / k, pin)
    files["LICENSE.txt"] = ((ROOT/"LICENSE").read_text("utf-8").rstrip("\n") + "\n").encode()
    for name in ["Entry.s", "Functions.s", "README.txt", "expected.json", "Linux.sh", "Win7-Test.cmd"]:
        text = (SRC / name).read_text("utf-8")
        if name.endswith((".cmd", ".txt")):
            text = text.replace("\n", "\r\n")
        files[name] = text.encode("utf-8-sig" if name.endswith(".txt") else "ascii")
    page = (SRC / "Index.html").read_text("utf-8")
    require(page.count("/*DEMO*/null") == 1, "viewer")
    demo = dict(SPEC["example"], callers=listings)
    content = json.dumps(demo, separators=(",", ":")).replace("<", "\\u003c")
    files["Index.html"] = page.replace("/*DEMO*/null", content).encode()
    files["Core.sha256"] = "".join(f"{hash_bytes(files[k])}  {k}\n" for k in sorted(files)).encode("ascii")
    return files


def build(a):
    with tempfile.TemporaryDirectory(dir=a.out.parent) as tmp:
        files = package(a.seed, a.cases, a.licenses, Path(tmp))
    with zipfile.ZipFile(a.out, "x") as out:
        for k, data in sorted(files.items()):
            entry = zipfile.ZipInfo("LeanAsm-Reloc/" + k, (2026, 12, 31, 0, 0, 0))
            executable = k.startswith("Linux/") or k.endswith(".sh")
            entry.create_system = 3
            entry.external_attr = (0o100755 if executable else 0o100644) << 16
            out.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(a.out) as check:
        require(check.namelist() == ["LeanAsm-Reloc/"+k for k in sorted(files)], "ZIP names")
        for k, data in files.items():
            require(check.read("LeanAsm-Reloc/"+k) == data, k)
    print(a.out.name, len(files), "files", a.out.stat().st_size, hash_bytes(a.out.read_bytes()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("seed", "cases", "licenses", "out"):
        cli.add_argument("--"+key, type=lambda p: Path(p).resolve(), required=True)
    build(cli.parse_args())
