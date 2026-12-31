#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Pack two native leaf compilers, their field descriptions and the offline function corpus."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tests/leaf"))
from cases import unpack, digest, parse, save
from verify import require, LEAF


def assets(win, linux, tools, native, inputs, results, inventory):
    files = {}
    def add(key, b):
        require(key not in files and re.fullmatch("[a-zA-Z0-9/_+.-]+", key) and ".." not in key, key)
        files[key] = b.read_bytes() if isinstance(b, Path) else b

    template = ROOT/"tests/leaf/kit"
    add("LICENSE", ROOT / "LICENSE")
    for k in ("lean-c-leaf.s", "leaf-object.inc", "leaf-parse.inc", "leaf-instructions.inc"):
        add("Source/lean4/"+k, ROOT / "lean4" / k)
    for group in ("LeanSDK", "Mathlib", "Packages"):
        folder = inventory / (group+"-index") / "LICENSES"
        require(folder.is_dir(), folder)
        for p in sorted(folder.rglob("*")):
            if p.is_file():
                k = "LICENSES/"+p.relative_to(folder).as_posix()
                if k in files:
                    require(p.read_bytes() == files[k], k)
                else:
                    add(k, p)
    for k in ["Windows/VerifyAssembly.exe", "Windows/lean-link.exe", "Windows/lean-link-elf.exe",
              "Windows/lean-fieldview.exe", "Linux/lean-link-elf", "Linux/lean-gui-link", "Linux/lean-fieldview"]:
        add(k, tools/k)
    add("Windows/lean-c-leaf.exe", win / "lean-c-leaf.exe")
    add("Windows/Leaf.field64", win / "Leaf.field64")
    add("Linux/lean-c-leaf", linux / "lean-c-leaf")
    add("Linux/Leaf.field64", linux / "Leaf.s")
    add("Linux/Direct", linux / "Direct")
    add("Example/Success.txt", linux / "Direct.txt")
    for k, dest in [("Direct", "Direct"), ("Assembled", "Assembled"), ("Control0", "Clang"), ("Control1", "GCC")]:
        require((native / (k+".txt")).read_bytes() == files["Example/Success.txt"], k)
        add("Windows/"+dest+".exe", native / (k+".exe"))
    require(digest((inputs / "Leaf.tsv").read_bytes()) == LEAF, "function index")
    add("Library.tsv", inputs / "Leaf.tsv")
    add("Results.json", results / "Results.json")
    require(files["Results.json"] == (linux / "Results.json").read_bytes(), "platform results")
    hashes = json.loads(files["Results.json"])["hashes"]
    lines = []
    for idx in range(35):
        code = f"{idx:03d}"
        key = f"C/C{code}.batch"
        add(key, inputs/Path(key).name)
        row = [code, digest(files[key])]
        for target in ("coff", "elf"):
            for ext in ("obj", "asm"):
                name = target + code + "." + ext
                data = (results / name).read_bytes()
                require(digest(data) == hashes[name], name)
                row.append(hashes[name])
                if idx == 1 and ext == "asm":
                    add("Example/"+target+".s", list(unpack(data))[926-512])
        lines.append(" ".join(row))
    add("Batches.txt", ("\n".join(lines)+"\n").encode())
    add("Library.bin", b"".join(files[f"C/C{n:03d}.batch"] for n in range(35)))
    bodies = list(unpack(files["Library.bin"]))
    require(len(bodies) == 17556 and len(files["Library.bin"]) <= 4194304, "catalog size")
    add("Example/Input.c", bodies[926])
    require(parse(bodies[926])[4] == (0, 6, 1, 8), "example")
    add("Example/Invalid.c", bodies[926].replace(b", 8);", b", 255);"))
    require(parse(files["Example/Invalid.c"]) is None, "invalid example")
    for name in ("Win7-Test.cmd", "Pick.cmd", "Linux.sh", "README.txt"):
        s = (template/name).read_text("utf8")
        checks = [f'call :check "{k.replace("/", chr(92))}" {digest(files[k])} || goto done'
                  for k in sorted(files) if (k.startswith("Windows/") or k.startswith("Example/") or k=="Linux/Leaf.field64")
                  and not k.endswith("/VerifyAssembly.exe")]
        s = s.replace("@WINCHECK@", "\n".join(checks))
        s = re.sub(r"@([\w_./-]+)@", lambda m: digest(files[m[1]]), s)
        if name.endswith(".cmd"):
            s = s.replace("\n", "\r\n")
            require(s.isascii(), name)
        add(name, s.encode())
    return files


def package(win, linux, tools, native, inputs, results, inventory, page, destination):
    files = assets(win, linux, tools, native, inputs, results, inventory)
    files["Index.html"] = page.read_bytes()
    pins = json.loads((ROOT / "tests/leaf/kit/pins.json").read_bytes())
    require({k: digest(v) for k, v in files.items()} == pins, "unexpected input hashes")
    files["SHA256SUMS.txt"] = "".join(pins[k]+"  "+k+"\n" for k in sorted(files)).encode()
    require(len(set(k.lower() for k in files)) == len(files), "portable path collision")
    with zipfile.ZipFile(destination, "x") as z:
        for k in sorted(files):
            executable = k == "Linux.sh" or (k.startswith("Linux/") and not k.endswith(".field64"))
            f = zipfile.ZipInfo("LeanAsm-Leaf/"+k, (2026, 12, 31, 0, 0, 0))
            f.create_system = 3
            f.external_attr = (0o100755 if executable else 0o100644) << 16
            z.writestr(f, files[k], zipfile.ZIP_DEFLATED, compresslevel=6)
    print("PASS", len(files), destination.stat().st_size, digest(destination.read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in "win linux tools native inputs results inventory page destination".split():
        p.add_argument(key, type=Path)
    package(**vars(p.parse_args()))
