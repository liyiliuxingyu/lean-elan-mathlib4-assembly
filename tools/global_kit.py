#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Pack two native global accessor compilers, their field descriptions and the offline function corpus."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tests/global"))
from verify_global import INDEX, unpack, digest, require
from catalog_global import RESULTS


def assets(win, linux, tools, native, inputs, results, inventory):
    files = {}
    def add(key, b):
        require(key not in files and re.fullmatch("[a-zA-Z0-9/_+.-]+", key) and ".." not in key, key)
        files[key] = b.read_bytes() if isinstance(b, Path) else b

    template = ROOT/"tests/global/kit"
    add("LICENSE", ROOT / "LICENSE")
    for k in ("lean-c-global.s","global-parse.inc","global-code.inc","global-object.inc","c-driver.inc","c-syntax.inc"):
        add("Source/lean4/"+k, ROOT / "lean4" / k)
    for k in ("GlobalTest.s","verify_global.py","cases_global.py","run_global.py",
              "groups_global.py","inspect_global.py","limits_global.py"):
        add("Source/tests/global/"+k,ROOT/"tests/global"/k)
    for k in ("call/cases_call.py","leaf/cases.py","leaf/native.py","leaf/verify.py"):
        add("Source/tests/"+k,ROOT/"tests"/k)
    for k in ("linked_global.py","live_global.py","catalog_global.py","Live.s"):
        add("Source/tests/global/"+k, ROOT/"tests/global"/k)
    add("Source/tests/init/verify_image.py",ROOT/"tests/init/verify_image.py")
    for k in ("Windows","Linux"):
        for x in ("Verified.tsv","Execution.txt","Images.json","Mathlib.tsv","Shift.tsv","Binomial.tsv","Dispatch.tsv","Archive.json"):
            add("Evidence/"+k+"/"+x,native/k/x)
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
    add("Windows/lean-c-global.exe", win / "lean-c-global.exe")
    add("Windows/Global.field64", win / "Global.field64")
    add("Linux/lean-c-global", linux / "lean-c-global")
    add("Linux/Global.field64", linux / "Global.field64")
    for i in range(8):
        key = f"{i:02d}"
        expected = (native/"Windows"/("Success"+key+".txt")).read_bytes()
        require(expected.startswith(b"PASS ") and b" cold=" in expected and expected.endswith(b"\n"), key)
        add("Example/Success"+key+".txt",expected)
        for k in ("Direct","Recovered","Clang","GCC"):
            add("Windows/"+k+key+".exe",native/"Windows"/(k+key+".exe"))
            if k in ("Direct","Recovered"):
                add("Linux/"+k+key,native/"Linux"/(k+key))
    require(digest((inputs/"Global.tsv").read_bytes())==INDEX,"function index")
    add("C/Global.tsv",inputs/"Global.tsv")
    add("C/Inputs.json",inputs/"Inputs.json")
    add("C/Capture.bin",inputs/"Capture.bin")
    for group in ("Windows","Linux"):
        for k in ("Limits.out","Results.json"):
            add("Evidence/"+group+"/"+k,native/group/k)
    add("Results.json", results / "Results.json")
    require(digest(files["Results.json"])==RESULTS,"verified objects")
    require(files["Results.json"] == (native / "Compiler.json").read_bytes(), "platform results")
    hashes = json.loads(files["Results.json"])["hashes"]
    lines = []
    for idx in range(30):
        code = f"{idx:03d}"
        key = f"C/C{code}.bin"
        add(key, inputs/Path(key).name)
        row = [code, digest(files[key])]
        for target in ("coff", "elf"):
            for ext in ("obj", "asm"):
                name = target + code + "." + ext
                data = (results / name).read_bytes()
                require(digest(data) == hashes[name], name)
                row.append(hashes[name])
                if idx == 28 and ext == "asm":
                    add("Example/"+target+".s", list(unpack(data))[47])
        lines.append(" ".join(row))
    add("Batches.txt", ("\n".join(lines)+"\n").encode())
    add("Quick.txt", ("\n".join(lines[i] for i in (0,28,29))+"\n").encode())
    bodies=list(unpack(files["C/C028.bin"]))
    add("Example/Input.c", bodies[47])
    require(b"lp_mathlib_nhds___redArg()" in bodies[47], "example")
    invalid=bodies[47].replace(b"__1_once,",b"__2_once,")
    require(invalid != bodies[47],"wrong token")
    add("Example/Invalid.c", invalid)
    for name in ("Win7-Test.cmd", "Win7-Full.cmd", "Pick.cmd", "Linux.sh", "README.txt"):
        s = (template/name).read_text("utf8")
        checks = [f'call :check "{k.replace("/", chr(92))}" {digest(files[k])} || goto done'
                  for k in sorted(files) if (k.startswith("Windows/") or k.startswith("Example/") or k=="Linux/Global.field64")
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
    pins = json.loads((ROOT / "tests/global/kit/pins.json").read_bytes())
    require({k: digest(v) for k, v in files.items()} == pins, "unexpected input hashes")
    files["SHA256SUMS.txt"] = "".join(pins[k]+"  "+k+"\n" for k in sorted(files)).encode()
    require(len(set(k.lower() for k in files)) == len(files), "portable path collision")
    with zipfile.ZipFile(destination, "x") as z:
        for k in sorted(files):
            executable = k == "Linux.sh" or (k.startswith("Linux/") and not k.endswith(".field64"))
            f = zipfile.ZipInfo("LeanAsm-Global/"+k, (2027, 1, 2, 0, 0, 0))
            f.create_system = 3
            f.external_attr = (0o100755 if executable else 0o100644) << 16
            z.writestr(f, files[k], zipfile.ZIP_DEFLATED, compresslevel=6)
    print("PASS", len(files), destination.stat().st_size, digest(destination.read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in "win linux tools native inputs results inventory page destination".split():
        p.add_argument(key, type=Path)
    package(**vars(p.parse_args()))
