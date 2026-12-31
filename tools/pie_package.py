#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Make the standalone PIE demonstration or the complete fixed-layout Linux build kit."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "tests/pie"
sys.path[:0] = [str(ROOT / "linux"), str(ROOT / "windows")]
import audit
import pie_layout as layout
from pie_layout import rt, require
from fixed_package import inventory

FIXED = "6955fa76e75c06d37827de23b7b3a0aa0c9aad9e01dcab9acf109416e2dcf7b3"
FIXED_LIST = "4327f628c327f4bf722f988ed099a3212926a5a0ebb22a376f4e85b361212fd4"
CLANG = "b11cab522199420e2053f099df944514ba8b5b0acd9a469a41cdee5eed298194"
NOTICE = "f9bc4423732350eb0b3f7ed7e91d530298476f8fec0c6c427a1c04ade22655af"
EXAMPLE = "ee78e629e91746c22207b4ca0e4eba20f341fed4dc6ab631ba5db9cb3b1ab987"
EXAMPLE_LAYOUT = "2952ed8d2260b5037494bca8c3d7a4fd80e42f6b571f00567d7b3cfc2105726d"
TOOLS = {
    "Windows": ("4cb91d6c3f1be13f6dd1ea4a38889cb1f47b3a8e44dbcd1e702500c598970b23",
                "08eebd6bd2714ebb35e62f5c8b9949d76bf22229c8d52fbe49de14eda3390441"),
    "Linux": ("f03072edf1d16361301b033340fc1cd7571fffc441abbdce4591020da0dc834d",
              "4e35c5ed7532699155f9dab2b6ee5e57555e03c782ee22d27e8dc558caa12b0c"),
}


def sign(path):
    return layout.hash_path(path).hex()


def script(name):
    text = (SRC / name).read_text("utf-8")
    if name.endswith(".sh"):
        return text.encode("ascii")
    return text.replace("\n", "\r\n").encode("utf-8-sig" if name.endswith(".txt") else "ascii")


def run(where, *cmd):
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC") if k in os.environ}
    env.update(PATH=str(Path(env["SystemRoot"]) / "System32"), TEMP=str(where), TMP=str(where))
    subprocess.run(cmd, cwd=where, env=env, check=True, stdin=subprocess.DEVNULL, timeout=600)


def build_small(a, tmp, stock):
    keep = ("Windows/", "Linux/", "Sources/", "Sample/Linux/", "LICENSE.txt")
    files = {}
    for info in stock.infolist():
        key = info.filename.split("/", 1)[1]
        if key.startswith(keep):
            body = stock.read(info)
            files[key] = body
            target = tmp / key
            target.parent.mkdir(exist_ok=True, parents=True)
            with target.open("xb") as stream:
                stream.write(body)
    require(len(files) == 48, "base files")
    win = tmp / "Windows"
    reader = win / "lean-object-elf.exe"
    assembler = win / "lean-assemble-elf.exe"

    def recover(key, obj, expected):
        require(sign(obj) == expected, str(obj))
        text = tmp / key
        text.parent.mkdir(exist_ok=True, parents=True)
        run(tmp, reader, "--image", obj, text)
        run(tmp, assembler, "--expect", expected, text, text.with_suffix(".o"))
        require(sign(text.with_suffix(".o")) == expected, "bad reassembly")
        files[key] = text.read_bytes()

    objs = files["Sources/Objects.txt"].decode("ascii")
    tools = "".join(f"{osname} lean-fixed fixed {h}\n" for osname, h in
                    (row.split() for row in files["Sources/Programs.txt"].decode().splitlines()))
    for key, path, obj, exe in [("Windows", a.windows, "pie.o", "lean-link-pie.exe"),
                                ("Linux", a.linux, "link-pie.o", "lean-link-pie")]:
        h, o = TOOLS[key]
        require(sign(path / exe) == h, "different " + exe)
        files[key + "/" + exe] = (path / exe).read_bytes()
        recover("Sources/" + key + "/pie.s", path / obj, o)
        objs += f"{key} pie {o}\n"
        tools += f"{key} lean-link-pie pie {h}\n"
    files["Sources/Objects.txt"] = objs.encode()
    files["Sources/Programs.txt"] = tools.encode()
    for key, body in files.items():
        if key.endswith(".exe"):
            audit.inspect(body)
    for name in ["Win7-Test.cmd", "Linux.sh", "README.txt"]:
        files[name] = script(name)

    # Assemble the two ordinary sources with an independent assembler.
    demo = tmp / "Reference"
    demo.mkdir()
    objs = ""
    for k in ("Entry", "Data"):
        file = k + ".s"
        source = (SRC / file).read_bytes()
        (demo / file).write_bytes(source)
        files["Original/" + file] = source
        rt.run(a.clang_dir, demo, "clang", ["-cc1as", "-triple", "x86_64-unknown-linux-gnu",
               "-filetype", "obj", "-target-cpu", "x86-64", "-target-feature", "+fast-15bytenop",
               file, "-o", k + ".o"], 8192)
        obj = demo / (k + ".o")
        h = sign(obj)
        objs += f"{k} {h}\n"
        recover("Demo/" + file, obj, h)
    files["Demo/Objects.txt"] = objs.encode()
    run(demo, win / "lean-fixed.exe", tmp / "Sample/Linux", "Box")
    inputs = ["Entry.o", "Data.o", "Box/libLeanAsm.a"]
    rt.run(a.clang_dir, demo, "ld.lld", ["-m", "elf_x86_64", "-pie", "--gc-sections",
           "--threads=2", "-z", "now", "-z", "relro", "-z", "noexecstack",
           "--dynamic-linker=" + rt.INTERP, "-Map=program.map", "-o", "xor3", *inputs,
           a.inputs / "sysroot" / rt.INTERP.lstrip("/")], 8192)
    layout.EXPECTED["xor3"] = EXAMPLE
    plan = demo / "xor3.layout"
    data = layout.encode("xor3", [demo / k for k in inputs], demo / "xor3", demo / "program.map", plan)
    require(data["layout_sha256"] == EXAMPLE_LAYOUT, "different demo layout")
    files["Demo/xor3.layout"] = plan.read_bytes()
    files["Demo/Info.json"] = rt.canonical(data)
    run(demo, a.windows / "lean-link-pie.exe", "xor3.layout", "Actual", *inputs)
    require(sign(demo / "Actual") == EXAMPLE, "native demo")
    if a.profiles:
        lines = ""
        for k in ("Scrt1", "crti", "crtn"):
            name = k + ".o"
            h = layout.INPUTS[name]
            recover("Startup/" + k + ".s", a.inputs / "sysroot/usr/lib" / name, h)
            lines += f"{k} {h}\n"
        files["Startup/Objects.txt"] = lines.encode()
        files["Startup/COPYRIGHT"] = a.copyright.read_bytes()
        for name in ("Full.cmd", "Full.sh", "FULL.txt"):
            files[name] = script(name)
        lines = ""
        for k, program in rt.SUITE.items():
            info = json.loads((a.profiles / k / "Info.json").read_bytes())
            name = "lake" if k == "lake" else program.lower()
            require(info["program"] == k and info["executable"] == name and
                    info["output_sha256"] == layout.EXPECTED[k] and
                    info["layout_sha256"] == layout.LAYOUTS[k], "wrong profile " + k)
            files["Profiles/" + k + ".json"] = rt.canonical(info)
            lines += f"{k} {name} {program} {layout.EXPECTED[k]}\n"
        files["Profiles/Targets.txt"] = lines.encode()
    files["Core.sha256"] = inventory({k: rt.digest(v) for k, v in files.items()})
    return files


def package(a):
    require(os.name == "nt", "build this distribution on the reference Windows host")
    require(bool(a.profiles) == bool(a.copyright), "full kit needs profiles and musl COPYRIGHT")
    require(not a.out.exists(), "select a new destination")
    require(sign(a.fixed) == FIXED, "wrong Linux fixed archive")
    require(sign(a.clang_dir / "clang.exe") == CLANG and
            sign(a.clang_dir / "ld.lld.exe") == layout.CLANG_LINKER, "wrong reference tools")
    rt.verify_inputs(a.inputs)
    if a.profiles:
        require(sign(a.copyright) == NOTICE, "wrong musl 1.2.5 COPYRIGHT")
    folder = "LeanAsm-PIE-Build" if a.profiles else "LeanAsm-PIE"
    hashes = {}
    seen = set()

    def emit(key, data):
        require(re.fullmatch(r"[a-zA-Z0-9_.'+/-]+", key) and not key.startswith("/")
                and ".." not in key and key.lower() not in seen, key)
        seen.add(key.lower())
        hashes[key] = rt.digest(data)
        item = zipfile.ZipInfo(folder + "/" + key)
        item.create_system = 3
        mode = 0o100755 if key.startswith("Linux/") or key.endswith(".sh") else 0o100644
        item.external_attr = mode << 16
        out.writestr(item, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=4)

    with zipfile.ZipFile(a.fixed) as stock:
        require(rt.digest(stock.read("LeanAsm-Fixed-Linux/SHA256SUMS.txt")) == FIXED_LIST, "manifest")
        with tempfile.TemporaryDirectory(dir=a.out.parent) as tmp:
            sample = build_small(a, Path(tmp), stock)
        with zipfile.ZipFile(a.out, "x") as out:
            for k, body in sorted(sample.items()):
                emit(k, body)
            if a.profiles:
                for k in rt.SUITE:
                    p = a.profiles / k / (k + ".layout")
                    require(sign(p) == layout.LAYOUTS[k], "modified layout " + k)
                    emit("Profiles/" + p.name, p.read_bytes())
                for item in stock.infolist():
                    k = item.filename.split("/", 1)[1]
                    if k.startswith(("Modules/", "Runtime/")):
                        emit(k, stock.read(item))
                        if len(hashes) % 2500 == 0:
                            print("Saved", len(hashes), "files", flush=True)
                require(sum(k.startswith("Modules/src/") for k in hashes) == 12120, "module count")
            emit("SHA256SUMS.txt", inventory(hashes))
    with zipfile.ZipFile(a.out) as check:
        require(check.namelist() == [folder + "/" + k for k in hashes], "ZIP names")
        for k, h in hashes.items():
            require(rt.digest(check.read(folder + "/" + k)) == h, k)
    print(folder, len(hashes), "files", sum(k.endswith(".s") for k in hashes),
          "assembly sources", a.out.stat().st_size, sign(a.out))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ("out", "fixed", "inputs", "clang-dir", "windows", "linux", "profiles", "copyright"):
        cli.add_argument("--" + field, type=lambda p: Path(p).resolve(), required=field not in ("profiles", "copyright"))
    package(cli.parse_args())
