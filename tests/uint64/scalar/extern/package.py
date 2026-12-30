#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a portable set of external ABI tests, dynamic input files and module comparisons."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(ROOT/"windows"))
from check_scalar import require
import audit

NAME = "LeanAsm-Extern"
FIXED = {
    "Mathlib-LICENSE": "b40930bbcf80744c86c46a12bc9da056641d722716c378f5659b9e555ef833e1",
    "Batteries-LICENSE": "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4",
    "Lean-LICENSE": "e872b4a399a9cd078babf679143a42d6277bc1ee152b6e286ea95b4cee8e227f",
    "Lean-LICENSES": "a064cac877128fb0ff3ce1caa858eb3a9ef57755885c5a7689642bbacaef0017",
    "Oracle.lean": "c83ff393302317f789ccc81f4c5e284207beea4b213e661ab43940d51ed3f6e0",
    "Domains.lean": "40a6b5de164be3f0fa456dfd27998acc5f1fdda3a7345a375a9d7d8b7d302126",
    "Inputs.json": "b0406785e4ec60e03db928b6edbb3e0d576e04ae0e846c77d850e2dc2db32364",
    "ModuleObjects.json": "6e69407982ac30c94a69514e93524633110e0db109361dca2ea829249f4c6287",
    "target.h": "263baabb1c835e6edea61270d393271330b97bf6da7df7b9fb8a63e436e4af0f",
    "CacheLean.json": "e563b065d558cca43c463883a6a9ddfb927d9fb156673feead2116a04c7944be",
    "Cache/Lean.c": "cf45bdfb18ce8cc7ea516da9e8cdc6c107b9c7881e80774461b3345241a2c53d",
    "Cache/Lean.lean": "2f2613acb61a7289b0b9c4761d7f243c6cc44b3b12df3b10508742cb8759b834",
    "CacheIO.json": "0ea2e69d4f7fab0376105201a24d2404e466f66e8f87d1dd93f556123852046d",
    "Cache/IO.c": "32a15d50be8097556fd4849c3387aa52a8e007d4d6b04d01514018b615fc8d10",
    "Cache/IO.lean": "edfbd583d4328e7d65c8cba5efd2299e15eee3021c5ebe27ef56eb22b62f5ea6",
    "PEmpty.json": "87003188ea1bf2a21a65b7979dae126ab73115bf5d3843ba638c77fb3bec663e",
    "Mathlib/CategoryTheory/PEmpty.c": "c00d9ce0fb7038db4ed49569546b946d8b50723d0d757c93bb3bbe9bd8b80a80",
    "Mathlib/CategoryTheory/PEmpty.lean": "1da15e1b8de0697d016521759f05d72a548f88ecf3a0629c655e04549a546d88",
    "Semigroup.json": "1b76a78c1301c95ebb5ebdd5d91f2e621e21018a608abe213c815db68d190a93",
    "Mathlib/Algebra/Group/Semigroup.c": "66b7b90913a0bb4d65d9d388d484225e14093e4710e39345b63d1d650db94f84",
    "Mathlib/Algebra/Group/Semigroup.lean": "bbe5d30b620e1ba4ca1b98d89af19b91bad6f8b31e9a55e6dbad6ca96c8fbe73",
    "Coding.json": "140ea262f08e3d8edab17d31dfd2654c40ffc95b0492a5089c2a1d9e5838b040",
    "Batteries/Data/Fin/Coding.c": "25029fa75d178dbb55a1e4538fffa504503e750afd97ab0a579f8ff59c1f4e30",
    "Batteries/Data/Fin/Coding.lean": "687ff6a3dd7ee99e472f590cae7945dde57cab98d3eae24fb7f13cfaa310f73a",
    "Selected/Windows/Root.o": "2d7b5210d8d846cdfe54492a87f56717fbca9a7382a1b79ce0e3afecb710a6d3",
    "Selected/Linux/Root.o": "d319a2c7ada75b7528291eb18567e968530243489776072b1b8bd5e74d2c7490",
    "Selected/Windows/Root.s": "f7758f010b24c2390307098d402072af626adf190f6330faeda7e2f98deac0f6",
    "Selected/Linux/Root.s": "3ef80066fb2303be0d1d333477ec134362fa91841547bbe01cca0ad663515b71",
    "Selected/Windows/Empty.o": "06dcfbb078557002499194b039262c27078a4588f4deecd5e2fdd53605d9fb23",
    "Selected/Linux/Empty.o": "689bd74eace208315ffdf8e3f9f21af7f2a44491e9cb83a3634633084e4534a1",
    "Selected/Windows/Empty.s": "fcf1fe4295f379be2826d3ebcf3bcda3e0ee95f363bd3058475968cf6e21c95b",
    "Selected/Linux/Empty.s": "6c0b5a704e7fd68b67d246f883abe07024ecce166eff4b12e0106200951526b3",
    "Selected/Windows/Semigroup.o": "e0384d0407ad403dfad89e932b4ee05bedf18d7249a67fdab37422940303ffe4",
    "Selected/Linux/Semigroup.o": "33fa1182a779b9c0eaf4fd68cf949d4616938242a0a36be6c36d261984e7a3ec",
    "Selected/Windows/Semigroup.s": "639bbe94cce96096d5cf12b2546b4fc4790ca0439a5733e0e35d5cdeb8f27724",
    "Selected/Linux/Semigroup.s": "03d6fb7a02ab21e4d7d222d1ec5c805d14f61bffe865d016053cfd2302bc5644",
    "Selected/Windows/Fin.o": "2213b35b646aedd6359e9e645518c53f8fd2a4835a35bb2d54f92d36fb30c69f",
    "Selected/Linux/Fin.o": "fd7dffdf9a96e1ce3c5921e1c0386b4ac8921e12683e31dfe778a6553afcd936",
    "Selected/Windows/Fin.s": "fe9a8e90b5a8e4f902ed8672df43b880f3f16d39dfe33f5f8c3355daa3661133",
    "Selected/Linux/Fin.s": "54bed38ace6123de08374e2c9fd61f04b694739a28cb00e8d1ceee688d993a80"
}


def digest(data):
    return sha256(data).hexdigest()


def crlf(p):
    return p.read_text(encoding="utf-8").replace("\n", "\r\n").encode()


def collect(a):
    files = {
        "LICENSE": (ROOT/"LICENSE").read_bytes(),
        "Mathlib-LICENSE": a.mathlib_license.read_bytes(),
        "Batteries-LICENSE": a.batteries_license.read_bytes(),
        "Lean-LICENSE": (a.lean_notices/"LICENSE").read_bytes(),
        "Lean-LICENSES": (a.lean_notices/"LICENSES").read_bytes(),
        "README.txt": b"\xef\xbb\xbf"+crlf(HERE/"Guide.txt"),
        "Win7-Test.cmd": crlf(ROOT/"windows/Extern-Test.cmd"),
        "Full.cmd": crlf(ROOT/"windows/Extern-Full.cmd"),
        "Test-Extern.sh": (ROOT/"linux/Extern-Test.sh").read_bytes().replace(b"\r\n", b"\n"),
        "ModuleObjects.json": (a.modules/"ModuleObjects.json").read_bytes(),
        "target.h": (a.modules/"Linux/CacheIO/target.h").read_bytes(),
    }
    files["Inputs.json"] = (a.reference/"Inputs.json").read_bytes()
    files["Expected/0.txt"] = b"0\n"
    files["Expected/1.txt"] = b"1\n"
    for k in ("Oracle.lean", "Domains.lean"):
        files[k] = (HERE/k).read_bytes().replace(b"\r\n", b"\n")
        require((a.reference/k).read_bytes() == files[k], k)
    for k in ("CacheLean", "CacheIO", "PEmpty", "Semigroup", "Coding"):
        files[k+".json"] = (a.reference/(k+".json")).read_bytes()
    refs = json.loads(files["Inputs.json"])
    labels = {entry["module"]: entry["label"] for entry in refs}
    require(len(labels) == 5 and all(all(r["equal"].values()) for r in refs), "source snapshot")
    for name in labels:
        for ext in (".lean", ".c"):
            k = name.replace(".", "/")+ext
            files[k] = (a.reference/k).read_bytes()
    modules = json.loads(files["ModuleObjects.json"])
    require(len(modules) == 10, "expected ten complete objects")
    for row in modules:
        k = row["target"]+"/"+labels[row["module"]]
        for f, h in row["sha256"].items():
            data = (a.modules/k/f).read_bytes()
            require(digest(data) == h and len(data) == row["bytes"][f], k, f)
            files["Modules/"+k+"/"+f] = data
        for f in ("FromCompiler.o", "Rebuilt.o"):
            require((a.modules/k/f).read_bytes() == files["Modules/"+k+"/Direct.o"], k, f)
    for platform, fmt in (("Windows", "coff"), ("Linux", "elf")):
        for stem in ("Root", "Empty", "Semigroup", "Fin"):
            for ext, again in ((".o", ".again.o"), (".s", ".rec.s")):
                data = (a.windows/fmt/(stem+ext)).read_bytes()
                require((a.windows/fmt/(stem+again)).read_bytes() == data, stem, again)
                files[f"Selected/{platform}/{stem}{ext}"] = data
    for name, pin in FIXED.items():
        require(digest(files[name]) == pin, "unrecognized file", name)
    for file in ("lean-c-extern", "RootProbe"):
        data = (a.linux/file).read_bytes()
        require(data.startswith(b"\x7fELF\x02\x01\x01") and data[16:20] == bytes((2, 0, 62, 0)), file)
        files["Linux/"+file] = data
    for name in ("lean-assemble", "lean-object", "lean-link"):
        files[f"Windows/{name}.exe"] = (a.tools/(name+".exe")).read_bytes()
    records = []
    for k in ("extern", "sha256", "wide", "host"):
        data = (a.compiler/(k+".o")).read_bytes()
        require((a.compiler/"Native"/(k+".o")).read_bytes() == data, k)
        if k == "host":
            require(data == (a.windows/"Host.o").read_bytes(), k)
        files["Sources/"+k+".s"] = (a.compiler/"Sources"/(k+".s")).read_bytes()
        records.append(k+" "+digest(data)+"\n")
    files["Sources/OBJECTS.txt"] = "".join(records).encode()
    require(files["Sources/OBJECTS.txt"] == (a.compiler/"Sources/OBJECTS.txt").read_bytes(), "object pins")
    for file in ("lean-c-extern.exe", "lean-link-wide.exe", "RootProbe.exe"):
        if file == "RootProbe.exe":
            image = (a.windows/file).read_bytes()
            require(image == (a.windows/"Expected.exe").read_bytes(), file)
        else:
            image = (a.compiler/file).read_bytes()
            require(image == (a.compiler/"Native"/file).read_bytes(), file)
        files["Windows/"+file] = image
        files["Sources/"+file+".txt"] = (digest(image)+"\n").encode()
    with tempfile.TemporaryDirectory() as td:
        for k, data in files.items():
            if k.startswith("Windows/"):
                (Path(td)/Path(k).name).write_bytes(data)
        report = audit.audit(Path(td))
        require(report.count("\nPASS\t") == 6, "expected six Windows programs")
        files["Windows/Win7-PE.txt"] = report.replace("\n", "\r\n").encode()
    files["SHA256SUMS.txt"] = "".join(f"{digest(v)}  {k}\n" for k, v in sorted(files.items())).encode()
    return files


def package(files, output):
    require(output.suffix.lower() == ".zip" and not os.path.lexists(output), "use a new ZIP")
    with zipfile.ZipFile(output, "x") as z:
        for k, data in sorted(files.items()):
            entry = zipfile.ZipInfo(NAME + "/" + k)
            entry.create_system = 3
            executable = k.startswith("Linux/") or k.endswith((".sh", ".exe"))
            entry.external_attr = (0o100755 if executable else 0o100644) << 16
            z.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(output) as z:
        require(len(z.infolist()) == len(files), "wrong member count")
        for k, data in files.items():
            require(z.read(NAME+"/"+k) == data, k)
    print("Verified", len(files), "files", digest(output.read_bytes()))



if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for flag in ("compiler", "tools", "windows", "linux", "modules",
                 "reference", "lean-notices", "mathlib-license", "batteries-license", "out"):
        p.add_argument("--"+flag, type=Path, required=True)
    args = p.parse_args()
    package(collect(args), args.out)
