#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Assemble a cross-target smoke kit, optionally including every Linux module."""
import argparse
from hashlib import sha256
import json
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"windows"))
import audit
from assembly_export import require
from pack_fixture import digest

TOOLS = "f03b265da78f382a5ea186a76009dab45443dea27c94415fe56d978e11f64dbd"
WINDOWS = "3a869e9a5eca7a2af769792392ec1ba4f17764771d15ea8b1b6524f6403b0ad4"
LINUX = "612088f377bf0509d6c89ddd46010dfaa561f9378176877fba502792c4130e09"
SAMPLES = {
    "Windows": "8c226545bd44d51cef31c09358df6e9b0722bdfdab57a046b3745da230849461",
    "Linux": "e481395ddf3fee44bdfb22455e2c90576225bb45ee297b34cc42153381d63bc3",
}
FULL = "df6547231f38b145b7de6240ed78a95c56f6c0440ee8275c234b2c06f288d4dc"
RUNTIME = "6cbf7b971311827a8af969370d9d97f41fc137003e6fb28f6361bf1e646ddeea"


def inventory(files):
    return "".join(h+"  "+k+"\n" for k, h in sorted(files.items())).encode("ascii")


def load(file, h):
    data = file.read_bytes()
    require(digest(data) == h, file)
    return data


def modules(path, stamp, count):
    raw = load(path/"ASSEMBLY.json", stamp)
    catalog = json.loads(raw)
    expect = catalog["files"]
    require(catalog["format"] == "LeanAsm.image64.v1" and len(expect) == count + 14, stamp)
    native = load(path/"NATIVE.json", catalog["native"])
    info = json.loads(native)
    require(info["members"] == count-5 and len(info["programs"]) == 5, count)
    yield "ASSEMBLY.json", raw
    yield "NATIVE.json", native
    yield "MODULES.tsv", load(path/"MODULES.tsv", info["modules_sha256"])
    for key, h in sorted(expect.items()):
        require(key.startswith("LICENSES/") or key.startswith("src/") and key.endswith(".s"), key)
        yield key, load(path/key, h)


def bootstrap(a):
    rows = load(a.seeds/"SHA256SUMS.txt", TOOLS).decode("ascii").splitlines()
    files = {}
    for line in rows:
        h, key = line.split("  ")
        if key.startswith(("Linux/", "Windows/")) or key == "LICENSE.txt":
            files[key] = load(a.seeds/key, h)
    progs, units = [], []
    for k, folder, app, h, objs in [
        ("Windows", a.windows, "lean-fixed.exe", WINDOWS, ["fixed", "sha256"]),
        ("Linux", a.linux, "lean-fixed", LINUX, ["fixed", "pack-sha256"])
    ]:
        files[k+"/"+app] = load(folder/app, h)
        progs.append(f"{k} {h}\n")
        for name in objs:
            obj = folder/(name+".o")
            key = "sha256" if name == "pack-sha256" else name
            with tempfile.TemporaryDirectory(dir=a.out.parent) as tmp:
                asm = Path(tmp)/"Unit.s"
                directory = "Windows" if sys.platform == "win32" else "Linux"
                reader = "lean-object-elf.exe" if directory == "Windows" else "lean-object-scalar"
                command = directory+"/"+reader
                require((a.seeds/command).read_bytes() == files[command], command)
                subprocess.run([a.seeds/command, "--image", obj, asm], cwd=tmp, check=True)
                files[f"Sources/{k}/{key}.s"] = asm.read_bytes()
                units.append(f"{k} {key} {digest(obj.read_bytes())}\n")
    files["Sources/Programs.txt"] = "".join(progs).encode("ascii")
    files["Sources/Objects.txt"] = "".join(units).encode("ascii")
    for k, h in SAMPLES.items():
        sample = dict(modules(a.samples/k, h, 14))
        for name, body in sample.items():
            files[f"Sample/{k}/{name}"] = body
        files[f"Sample/{k}.txt"] = "".join(name+"\n" for name in sorted(sample)).encode("ascii")
    for name, src in [("Linux.sh", "fixed.sh"), ("Win7-Test.cmd", "Fixed-Test.cmd"),
                      ("README.txt", "FIXED.txt")]:
        files[name] = script(src)
    for name, body in files.items():
        if name.endswith(".exe"):
            audit.inspect(body)
    files["Core.sha256"] = inventory({k: digest(v) for k, v in files.items()})
    return files


def script(name):
    text = (ROOT/"tests/export"/name).read_text("utf-8")
    if name.endswith(".sh"):
        return text.encode("ascii")
    return text.replace("\n", "\r\n").encode("utf-8-sig" if name.endswith(".txt") else "ascii")


def bundle(a):
    full = a.modules is not None
    require(full == (a.runtime is not None), "provide both modules and runtime for the full kit")
    prefix = "LeanAsm-Fixed-Linux" if full else "LeanAsm-Fixed"
    hashes = {}
    distinct = set()

    def emit(key, data):
        require(re.fullmatch(r"[a-zA-Z0-9_.'+/-]+", key) and not key.startswith("/")
                and ".." not in key and key.lower() not in distinct, key)
        distinct.add(key.lower())
        hashes[key] = digest(data)
        mode = 0o100755 if key.startswith("Linux/") or key.endswith(".sh") else 0o100644
        info = zipfile.ZipInfo(prefix+"/"+key)
        info.create_system = 3
        info.external_attr = mode << 16
        archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=4)

    files = bootstrap(a)
    with zipfile.ZipFile(a.out, "x", allowZip64=True) as archive:
        if full:
            names = {p.relative_to(a.runtime).as_posix(): digest(p.read_bytes())
                     for p in a.runtime.rglob("*") if p.is_file()}
            require(digest(inventory(names)) == RUNTIME, "wrong Linux runtime")
            for key, h in names.items():
                files["Runtime/"+key] = load(a.runtime/key, h)
            files["Full.sh"] = script("fixed-full.sh")
            files["Full.cmd"] = script("Fixed-Full.cmd")
        for key, value in sorted(files.items()):
            emit(key, value)
        if full:
            for i, (key, body) in enumerate(modules(a.modules, FULL, 12120), 1):
                emit("Modules/"+key, body)
                if i % 2500 == 0:
                    print("Saved", i, "Linux inputs", flush=True)
        emit("SHA256SUMS.txt", inventory(hashes))
    with zipfile.ZipFile(a.out) as check:
        require(check.namelist() == [prefix+"/"+k for k in hashes], "ZIP names")
        for key, expected in hashes.items():
            require(digest(check.read(prefix+"/"+key)) == expected, key)
    total = sha256()
    with a.out.open("rb") as f:
        while block := f.read(1 << 20):
            total.update(block)
    print(prefix, len(hashes), "files", sum(k.endswith(".s") for k in hashes), "assembly sources",
          a.out.stat().st_size, total.hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("seeds", "windows", "linux", "samples", "out", "modules", "runtime"):
        parser.add_argument("--" + name, type=lambda p: Path(p).resolve(),
                            required=name not in {"modules", "runtime"})
    bundle(parser.parse_args())
