#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Pack two native object-call compilers, their field descriptions and the offline function corpus."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tests/call"))
from cases_call import unpack, digest, parse_call, save, require
from verify_call import INDEX
from call_catalog import RESULTS, CHAINS


def assets(win, linux, tools, native, inputs, results, inventory):
    files = {}
    def add(key, b):
        require(key not in files and re.fullmatch("[a-zA-Z0-9/_+.-]+", key) and ".." not in key, key)
        files[key] = b.read_bytes() if isinstance(b, Path) else b

    template = ROOT/"tests/call/kit"
    add("LICENSE", ROOT / "LICENSE")
    for k in ("lean-c-call.s", "call-object.inc", "call-parse.inc", "call-instructions.inc"):
        add("Source/lean4/"+k, ROOT / "lean4" / k)
    add("Source/ChainTest.s", ROOT / "tests/call/ChainTest.s")
    add("Source/Calls.s", ROOT / "tests/call/Calls.s")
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
    add("Windows/lean-c-call.exe", win / "lean-c-call.exe")
    add("Windows/Call.field64", win / "Call.field64")
    add("Linux/lean-c-call", linux / "lean-c-call")
    add("Linux/Call.field64", linux / "Call.s")
    add("Linux/Direct", native / "Linux/Direct")
    add("Linux/Assembled", native / "Linux/Recovered")
    add("Example/Success.txt", native / "Windows/Direct.txt")
    require(files["Example/Success.txt"]==b"PASS 16058 chains, 64232 calls without cold path\n","trials")
    for k in ("Direct", "Assembled", "Clang", "GCC"):
        require((native / "Windows" / (k+".txt")).read_bytes() == files["Example/Success.txt"], k)
        add("Windows/"+k+".exe", native / "Windows" / (k+".exe"))
    require(digest((inputs / "Calls.tsv").read_bytes()) == INDEX, "function index")
    add("Library.tsv", inputs / "Calls.tsv")
    add("Chains.tsv", native / "Chains.tsv")
    require(digest(files["Chains.tsv"])==CHAINS,"closed chain index")
    add("Leaf-160.html", native / "Leaf-160.html")
    require(digest(files["Leaf-160.html"])=="a6c9efe16a2381a54b6f978d8367350f967acc0c55944ce2ccb3997f09fecca8","leaf page")
    add("Results.json", results / "Results.json")
    require(digest(files["Results.json"])==RESULTS,"verified objects")
    require(files["Results.json"] == (linux / "Results.json").read_bytes(), "platform results")
    hashes = json.loads(files["Results.json"])["hashes"]
    lines = []
    for idx in range(390):
        code = f"{idx:04d}"
        key = f"C/C{code}.batch"
        add(key, inputs/Path(key).name)
        row = [code, digest(files[key])]
        for target in ("coff", "elf"):
            for ext in ("obj", "asm"):
                name = target + code + "." + ext
                data = (results / name).read_bytes()
                require(digest(data) == hashes[name], name)
                row.append(hashes[name])
                if idx == 223 and ext == "asm":
                    add("Example/"+target+".s", list(unpack(data))[472])
        lines.append(" ".join(row))
    add("Batches.txt", ("\n".join(lines)+"\n").encode())
    add("Quick.txt", ("\n".join(lines[i] for i in (0,223,389))+"\n").encode())
    bodies=list(unpack(files["C/C0223.batch"]))
    add("Example/Input.c", bodies[472])
    sample=parse_call(bodies[472])
    require(sample[1]==7 and sample[4]==(70,5,4,3,2),"example")
    add("Example/Invalid.c", bodies[472].replace(b"lean_dec(v_b_18_);",b"lean_dec(v_self_19_);"))
    require(parse_call(files["Example/Invalid.c"]) is None,"invalid example")
    for name in ("Win7-Test.cmd", "Pick.cmd", "Linux.sh", "README.txt"):
        s = (template/name).read_text("utf8")
        checks = [f'call :check "{k.replace("/", chr(92))}" {digest(files[k])} || goto done'
                  for k in sorted(files) if (k.startswith("Windows/") or k.startswith("Example/") or k=="Linux/Call.field64")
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
    pins = json.loads((ROOT / "tests/call/kit/pins.json").read_bytes())
    require({k: digest(v) for k, v in files.items()} == pins, "unexpected input hashes")
    files["SHA256SUMS.txt"] = "".join(pins[k]+"  "+k+"\n" for k in sorted(files)).encode()
    require(len(set(k.lower() for k in files)) == len(files), "portable path collision")
    with zipfile.ZipFile(destination, "x") as z:
        for k in sorted(files):
            executable = k == "Linux.sh" or (k.startswith("Linux/") and not k.endswith(".field64"))
            f = zipfile.ZipInfo("LeanAsm-Calls/"+k, (2027, 1, 1, 0, 0, 0))
            f.create_system = 3
            f.external_attr = (0o100755 if executable else 0o100644) << 16
            z.writestr(f, files[k], zipfile.ZIP_DEFLATED, compresslevel=6)
    print("PASS", len(files), destination.stat().st_size, digest(destination.read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in "win linux tools native inputs results inventory page destination".split():
        p.add_argument(key, type=Path)
    package(**vars(p.parse_args()))
