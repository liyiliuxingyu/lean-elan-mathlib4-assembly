#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Combine reviewed Windows release inputs with a dual-target Mathlib exercise."""
import argparse
import io
import json
import os
from pathlib import Path
import tempfile
import zipfile

import audit
import builder
import combined as c
from rebuild_sdk import digest, require, stable

HERE = Path(__file__).resolve().parent / "suite"
PORTABLE = (
    ("Stage111/LeanAsm-Windows-x64.zip", "453843528327555221c6389ac2367bd83a41234c7c91cae2b9884fbc621dde4a"),
    ("Stage92/LeanInspect-Windows-x64.zip", "4d97dd0cd174a1d6c68dec990cbd35cea033774645e229825373025773c01619"),
    ("Stage102/LeanELF-Windows-x64.zip", "a801a4925d21f86981cab28306b2f3d03dced5053fefe2d010c80f1cdd6edd51"),
    ("Stage104/LeanModule-Windows-x64.zip", "8f209aa72e72559dd1ab1f95ddce3c53cd0c3d32767d700abfa5ad66c549f8d4"),
    ("Stage110/LeanAsm-Examples-125.zip", "e0c6ad651c21a840e79a9a946e5ac5d591c2da7d960698efdb7d2c94ef2e1348"),
    ("Stage111/LeanAsm-Window.zip", "bd07b334caecee382d2269e831c87d3d44bc26ac25ce16e58dbdd125b02aba29"),
)
LAB = ("Stage107/LeanAsm-Proof-Lab.zip", "857f616232c8e60e02f5f7ffe9201e5790d1e6562b7031d7e01f64689a999b1e")
BASE = ("Stage91/LeanAsm-Windows-Complete-x64.zip", "ffd41dc665308a65d7aa6d90972ed26b1684989596e7721f41ff94966bb6087e")
BUILDER = ("Stage92/Lean-Builder-92-Windows-x64.zip", "36bc436bfc42000c69c6a41cbb44b7d22b792f4ecdd3c47a71e2bcdf58e55b95")
MODULES = {
    "Windows": "a398b43acf30677d0fdca6e94433177ba0ae4fab8882e710391a9b9edcfac322",
    "Linux": "6d804e7f22789f999c3810055bfeb68c5c732061ef913506f0dc9b4371b8c32a",
}
NATIVE = "1f7dcbf6581c6acd9da0d59ae05d97d781183631791b6d4227002882592369ac"
VIA_C = "1167e7ea6060a84ec10d06cd76f79e9881ed12716c5ada10db3f7c2a676d209b"


def checked(root, spec):
    name, expected = spec
    file = root / name
    with file.open("rb") as stream:
        require(c.transfer(stream) == expected, "unexpected release input " + name)
    return file


def add(files, key, data):
    c.validate_name(key)
    require(key not in files, "duplicate file " + key)
    files[key] = data


def script(name):
    body = (HERE / name).read_text(encoding="utf-8-sig").replace("\n", "\r\n")
    return body.encode("ascii" if name.endswith(".cmd") else "utf-8-sig")


def mathlib(files, root):
    for system, expected in MODULES.items():
        name = "LeanAsm-Modules-" + system + "-x64"
        prefix = name + "/"
        source = checked(root, ("Stage102/" + name + ".zip", expected))
        with zipfile.ZipFile(source) as z:
            rows = z.read(prefix + "INDEX.tsv").decode().splitlines()[1:]
            row, = [line.split("\t") for line in rows if line.startswith("Mathlib.Data.UInt\t")]
            require(len(rows) == 12120 and len(row) == 12 and row[-1] == "modules/m0079/m007978",
                    "unexpected module index")
            for n, (ext, leaf) in enumerate([(".s", "Code.s"), (".o", "Module.o"), (".txt", "Listing.txt")]):
                data = z.read(prefix + row[-1] + ext)
                require(len(data) == int(row[3+n]) and digest(data) == row[6+n], "invalid module member")
                add(files, row[0] + "/" + system + "/" + leaf, data)
            for path in z.namelist():
                if path.startswith(prefix + "LICENSES/"):
                    key = row[0] + "/" + path[len(prefix):]
                    data = z.read(path)
                    if key in files:
                        require(files[key] == data, "license mismatch")
                    else:
                        add(files, key, data)


def examples(files, reference, full):
    mix = files[c.PORTABLE + "examples/Mix.lean"]
    require(mix.count(b" * 3 ") == 1, "expected the Mix example")
    add(files, "Compare/Mix.lean", mix)
    add(files, "Compare/22.txt", b"22\n")
    add(files, "Compare/32.txt", b"32\n")
    add(files, "Compare/Mix5.lean", mix.replace(b" * 3 ", b" * 5 "))
    asm = (reference / "Native/Program.s").read_bytes()
    require(digest(asm) == NATIVE and asm.count(b"0x0000000000000003") == 1, "native reference")
    add(files, "Compare/Edited.s", asm.replace(b"0x0000000000000003", b"0x0000000000000005"))
    if full:
        program = (HERE / "WithMain.lean").read_text(encoding="utf-8").encode()
        require(program.startswith(mix + b"\n") and program.count(b" * 3 ") == 1, "different Mix input")
        add(files, "Compare/WithMain.lean", program)
        add(files, "Compare/WithMain5.lean", program.replace(b" * 3 ", b" * 5 "))
        asm = (reference / "ViaMain/Program.s").read_bytes()
        require(digest(asm) == VIA_C, "C route reference")
        for r in (b"rax", b"rdx", b"rcx"):
            old = b"\tlea\t" + r + b", [" + r + b" + 2*" + r + b"]\n"
            require(asm.count(old) == 1, "unexpected multiplier in " + str(r))
            asm = asm.replace(old, old.replace(b" + 2*", b" + 4*"))
        add(files, "Compare/Edited-C.s", asm)


def read_lab(files, root):
    with zipfile.ZipFile(checked(root, LAB)) as z:
        require(len(z.infolist()) == 18, "unexpected proof experiment")
        for entry in z.infolist():
            require(entry.filename.startswith("Proof-Lab/"), "wrong lab root")
            add(files, entry.filename, z.read(entry))


def portable(root, reference, full):
    files = {}
    for spec in PORTABLE:
        with zipfile.ZipFile(checked(root, spec)) as z:
            for entry in z.infolist():
                add(files, entry.filename, z.read(entry))
    require(files["LeanAsm-Examples/bin/lean-v5-check.exe"] ==
            files[c.PORTABLE + "bin/lean-v5-check.exe"], "different proof checkers")
    require(files["LeanAsm-Window/Windows/lean.exe"] == files[c.PORTABLE + "bin/lean.exe"],
            "different interval compilers")
    with tempfile.TemporaryDirectory() as tmp:
        for name, data in files.items():
            if name.lower().endswith((".exe", ".dll")):
                p = Path(tmp) / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(data)
        summary = audit.audit(Path(tmp))
        require(summary.count("\nPASS\t") == 44, "unexpected PE count")
    if full:
        summary = summary.replace("in this folder", "in the portable components")
    add(files, "Win7-PE.txt", summary.replace("\n", "\r\n").encode())
    mathlib(files, root)
    examples(files, reference, full)
    add(files, "README.txt", script("Full.txt" if full else "Portable.txt"))
    for name in ("Win7-Test.cmd", "Test-UInt64.cmd", "Test-Mathlib.cmd"):
        add(files, name, script(name))
    if full:
        read_lab(files, root)
        add(files, "Portable.txt", script("Portable.txt"))
        for name in ("Test-All.cmd", "Compare-Routes.cmd"):
            add(files, name, script(name))
    return files


def upgrade(build, root, files):
    with zipfile.ZipFile(checked(root, BASE)) as base, zipfile.ZipFile(checked(root, BUILDER)) as tools:
        prior = c.manifest(base)
        prefix = "Lean-Builder-92/"
        config = json.loads(tools.read(prefix + builder.MANIFEST))
        builder.validate(config)
        require(config.get("native_listing") == 1 and config["compiler"] == prior[c.OFFLINE + "bin/lean.exe"],
                "compiler and builder must match")
        content = config["files"]
        require({prefix + k for k in [*content, builder.MANIFEST]} == set(tools.namelist()),
                "unexpected builder contents")
        for name in sorted(content):
            if name in ("lean-v5-check.exe", "lean-object.exe", "lean-assemble.exe"):
                raw = files[c.PORTABLE + "bin/" + name]
                content[name] = digest(raw)
                build.add(c.BUILDER + name, io.BytesIO(raw))
            else:
                with tools.open(prefix + name) as fp:
                    build.add(c.BUILDER + name, fp, content[name])
        builder.validate(config)
        build.add(c.BUILDER + builder.MANIFEST, io.BytesIO(stable(config)))
        for item in base.infolist():
            name = item.filename[len(c.FOLDER):]
            if name.startswith((c.BUILDER, c.PORTABLE)) or name in ("README.txt", "Test-All.cmd", c.LIST):
                continue
            with base.open(item) as fp:
                build.add(name, fp, prior[name])
    c.native_inventories(build.sums)


def verify_portable(archive, expected):
    with zipfile.ZipFile(archive) as z:
        require(len(z.infolist()) == len(expected) and
                set(z.namelist()) == {c.FOLDER + k for k in expected}, "wrong output directory")
        for name, checksum in expected.items():
            require(digest(z.read(c.FOLDER + name)) == checksum, "readback differs " + name)
    with archive.open("rb") as f:
        return c.transfer(f)


def package(root, reference, full, output, reserve_mib=0):
    c.headroom(reserve_mib)
    require(output.suffix.lower() == ".zip" and not os.path.lexists(output), "use a fresh ZIP path")
    output.parent.mkdir(parents=True, exist_ok=True)
    files = portable(root, reference, full)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        draft = Path(tmp) / output.name
        with zipfile.ZipFile(draft, "x", allowZip64=True) as z:
            build = c.Archive(z, reserve_mib)
            for name, data in sorted(files.items()):
                build.add(name, io.BytesIO(data))
            if full:
                upgrade(build, root, files)
                build.finish()
            else:
                lines = "".join(f"{h}  {k}\n" for k, h in sorted(build.sums.items()))
                build.add(c.LIST, io.BytesIO(lines.encode()))
        signature = (c.check(draft, build.sums, reserve_mib=reserve_mib) if full
                     else verify_portable(draft, build.sums))
        if os.name == "nt":
            draft.rename(output)
        else:
            os.link(draft, output)
    print("Verified", len(build.sums), "files", output.stat().st_size, "bytes", signature, output, flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs", type=Path, required=True, help="reviewed StageNN release directories")
    p.add_argument("--reference", type=Path, required=True, help="known Mix assembly output directories")
    p.add_argument("--full", action="store_true", help="include the offline compiler, builder and rebuild kits")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--reserve-mib", type=int, default=0, help="wait for available memory on Windows")
    args = p.parse_args()
    package(args.inputs, args.reference, args.full, args.output, args.reserve_mib)


if __name__ == "__main__":
    main()
