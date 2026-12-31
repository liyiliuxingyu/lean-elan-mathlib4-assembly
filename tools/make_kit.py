#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Pack two native object allocation compilers, their field descriptions and the offline function corpus."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tests/make"))
from cases_make import unpack, digest, parse_make, save, require
from verify_make import INDEX
from make_catalog import RESULTS


def assets(win, linux, tools, native, inputs, results, inventory):
    files = {}
    def add(key, b):
        require(key not in files and re.fullmatch("[a-zA-Z0-9/_+.-]+", key) and ".." not in key, key)
        files[key] = b.read_bytes() if isinstance(b, Path) else b

    template = ROOT/"tests/make/kit"
    add("LICENSE", ROOT / "LICENSE")
    for k in ("lean-c-make.s","make-parse.inc","make-code.inc","c-driver.inc","c-native.inc","c-patterns.inc","c-syntax.inc"):
        add("Source/lean4/"+k, ROOT / "lean4" / k)
    for k in ("Invoke.s","MakeTest.s"):
        add(("Source/Invoke/" if k=="Invoke.s" else "Source/")+k, ROOT / "tests/make" / k)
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
        add(k, (native if k.endswith(("lean-link-elf.exe","lean-link-elf")) else tools)/k)
    add("Windows/lean-c-make.exe", win / "lean-c-make.exe")
    add("Windows/Make.field64", win / "Make.field64")
    add("Linux/lean-c-make", linux / "lean-c-make")
    add("Linux/Make.field64", linux / "Make.s")
    for prefix,ok in (("",b"PASS 10758 outputs, 64548 checks with control allocator\n"),
                      ("Invoke",b"PASS 298 closures, 1192 calls through actual code pointers\n")):
        ref="Example/"+prefix+"Success.txt"
        add(ref,native/"Windows"/(prefix+"Direct.txt"))
        require(files[ref]==ok,ref)
        for k in ("Direct","Assembled","Clang","GCC"):
            require((native/"Windows"/(prefix+k+".txt")).read_bytes()==ok,k)
            add("Windows/"+prefix+k+".exe",native/"Windows"/(prefix+k+".exe"))
            if k in ("Direct","Assembled"):
                require((native/"Linux"/(prefix+k+".txt")).read_bytes()==ok,k)
                add("Linux/"+prefix+k,native/"Linux"/(prefix+k))
    require(digest((inputs/"Make.tsv").read_bytes())==INDEX,"function index")
    add("Library.tsv",inputs/"Make.tsv")
    add("Source/Plan.inc",native/"Plan.inc")
    add("Source/Invoke/Plan.inc",native/"InvokePlan.inc")
    add("Results.json", results / "Results.json")
    require(digest(files["Results.json"])==RESULTS,"verified objects")
    require(files["Results.json"] == (linux / "Results.json").read_bytes(), "platform results")
    hashes = json.loads(files["Results.json"])["hashes"]
    lines = []
    for idx in range(22):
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
                if idx == 8 and ext == "asm":
                    add("Example/"+target+".s", list(unpack(data))[463])
        lines.append(" ".join(row))
    add("Batches.txt", ("\n".join(lines)+"\n").encode())
    add("Quick.txt", ("\n".join(lines[i] for i in (0,8,21))+"\n").encode())
    bodies=list(unpack(files["C/C008.batch"]))
    add("Example/Input.c", bodies[463])
    sample=parse_make(bodies[463])
    require(sample[1]==3 and sample[3]==4 and sample[4]==(0,1,2),"example")
    add("Example/Invalid.c", bodies[463].replace(b"), 4, 3);",b"), 3, 3);"))
    require(parse_make(files["Example/Invalid.c"]) is None,"invalid example")
    for name in ("Win7-Test.cmd", "Pick.cmd", "Linux.sh", "README.txt"):
        s = (template/name).read_text("utf8")
        checks = [f'call :check "{k.replace("/", chr(92))}" {digest(files[k])} || goto done'
                  for k in sorted(files) if (k.startswith("Windows/") or k.startswith("Example/") or k=="Linux/Make.field64")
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
    pins = json.loads((ROOT / "tests/make/kit/pins.json").read_bytes())
    require({k: digest(v) for k, v in files.items()} == pins, "unexpected input hashes")
    files["SHA256SUMS.txt"] = "".join(pins[k]+"  "+k+"\n" for k in sorted(files)).encode()
    require(len(set(k.lower() for k in files)) == len(files), "portable path collision")
    with zipfile.ZipFile(destination, "x") as z:
        for k in sorted(files):
            executable = k == "Linux.sh" or (k.startswith("Linux/") and not k.endswith(".field64"))
            f = zipfile.ZipInfo("LeanAsm-Make/"+k, (2027, 1, 1, 0, 0, 0))
            f.create_system = 3
            f.external_attr = (0o100755 if executable else 0o100644) << 16
            z.writestr(f, files[k], zipfile.ZIP_DEFLATED, compresslevel=6)
    print("PASS", len(files), destination.stat().st_size, digest(destination.read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in "win linux tools native inputs results inventory page destination".split():
        p.add_argument(key, type=Path)
    package(**vars(p.parse_args()))
