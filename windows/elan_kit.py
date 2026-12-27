#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Package an offline Elan build with a native packer and GNU ld, without GCC."""
import argparse
import json
from pathlib import Path
import zipfile

from elan_images import file_in
from elan_pack import ROOT
from elan_startup import catalog, check
from rebuild_sdk import digest, hash_path, require

TOOLS = ROOT / "tools/elan-linker.json"
TOOLS_SHA256 = "901564c45e699a3131d49b117b2d3780f04b0e30f86d503d0ebad543802c7f79"


def tools():
    data = TOOLS.read_bytes()
    require(digest(data) == TOOLS_SHA256, "different GNU ld reference")
    return json.loads(data)


def source_files(source):
    check(source)
    meta = catalog()
    require(json.loads(file_in(source, "STARTUP.json").read_bytes()) == meta, "startup metadata")
    core = json.loads(file_in(source, "ELAN-SOURCES.json").read_bytes())
    yield from ["ELAN.tsv", "ld.rsp", "IMAGES.json", "UNITS.tsv", "REFERENCE.tsv",
                "ELAN-SOURCES.json", "ALL-UNITS.tsv", "STARTUP.json"]
    yield from (f"Images/e{i:03}.s" for i in range(785))
    yield from (k for k in core["files"] if k.startswith("LICENSES/"))
    yield from ("LICENSES/MinGW/" + k for k in meta["licenses"])


def create(dest, src, tools_bin, mingw):
    require(dest.name == "Elan-Rebuild" and not dest.exists(), "use a new Elan-Rebuild folder")
    require(all(not dest.is_relative_to(p) for p in (src, tools_bin, mingw)), "separate output")
    dest.mkdir(parents=True)

    def copy(base, key, target, h=None):
        path = file_in(base, key)
        data = path.read_bytes()
        require(h is None or digest(data) == h, "changed input " + key)
        out = dest / target
        out.parent.mkdir(exist_ok=True, parents=True)
        with out.open("xb") as f:
            f.write(data)

    for name in source_files(src):
        copy(src, name, "Elan-Windows-Images/" + name)
    for name in ["lean-object.exe", "lean-assemble.exe", "lean-pack.exe"]:
        copy(tools_bin, name, "bin/" + name)
    for name, h in tools().items():
        target = name if name.startswith("bin/") else "LICENSES/MinGW/" + name
        copy(mingw, name, target, h)
    copy(ROOT, "LICENSE", "LICENSES/LeanAsm/LICENSE")
    for key, name, enc in [("Build-Elan.cmd", "Build-Elan.cmd", "ascii"),
                           ("Elan-Rebuild.txt", "README.txt", "utf-8-sig")]:
        text = (ROOT / "windows" / key).read_text(encoding="utf-8-sig")
        (dest / name).write_bytes(text.replace("\n", "\r\n").encode(enc))
    check(dest / "Elan-Windows-Images")
    files = {f.relative_to(dest).as_posix(): hash_path(f) for f in dest.rglob("*") if f.is_file()}
    require(not any(n.endswith(("elan.exe", ".o", ".obj", ".rlib", ".a")) for n in files),
            "unexpected binary payload")
    rows = "".join(f"{files[key]}  {key}\n" for key in sorted(files))
    (dest / "SHA256SUMS.txt").write_bytes(rows.encode("utf-8"))
    print(len(files), "checksums. No Elan binary or input objects in kit")


def write_zip(folder, dest):
    require(not dest.exists() and not dest.is_relative_to(folder), "new zip outside the package")
    dest.parent.mkdir(exist_ok=True, parents=True)
    files = [p for p in sorted(folder.rglob("*")) if p.is_file()]
    with zipfile.ZipFile(dest, "x", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in files:
            z.write(p, p.relative_to(folder.parent).as_posix())
    with zipfile.ZipFile(dest) as z:
        require(z.namelist() == [p.relative_to(folder.parent).as_posix() for p in files], "zip names")
        for name, p in zip(z.namelist(), files, strict=True):
            require(z.read(name) == p.read_bytes(), "archive mismatch " + name)
    print(len(files), "files in ZIP", hash_path(dest))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path)
    for key in ("bin", "mingw", "out"):
        ap.add_argument("--" + key, type=Path, required=True)
    ap.add_argument("--zip", type=Path)
    a = ap.parse_args()
    folder = a.out.resolve()
    create(folder, a.source.resolve(strict=True), a.bin.resolve(strict=True),
           a.mingw.resolve(strict=True))
    if a.zip:
        write_zip(folder, a.zip.resolve())


if __name__ == "__main__":
    main()
