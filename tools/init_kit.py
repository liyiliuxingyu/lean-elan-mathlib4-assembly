#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Pack two native module initialization compilers, their field descriptions and the offline function corpus."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tests/init"))
from verify_init import INDEX, BATCH, unpack, digest, parse, require
from init_catalog import RESULTS


def assets(win, linux, tools, native, inputs, results, inventory):
    files = {}
    def add(key, b):
        require(key not in files and re.fullmatch("[a-zA-Z0-9/_+.-]+", key) and ".." not in key, key)
        files[key] = b.read_bytes() if isinstance(b, Path) else b

    template = ROOT/"tests/init/kit"
    add("LICENSE", ROOT / "LICENSE")
    for k in ("lean-c-init.s","init-parse.inc","init-code.inc","init-object.inc",
              "init-symbols.inc","c-driver.inc"):
        add("Source/lean4/"+k, ROOT / "lean4" / k)
    add("Source/GraphTest.s", ROOT / "tests/init/GraphTest.s")
    add("Source/Graph.inc", native / "Graph.inc")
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
    add("Windows/lean-c-init.exe", win / "lean-c-init.exe")
    add("Windows/Init.field64", win / "Init.field64")
    add("Linux/lean-c-init", linux / "lean-c-init")
    add("Linux/Init.field64", linux / "Init.s")
    ok = b"PASS 32448 initializers, 143174 dependency calls, 2178 controlled targets\n"*4
    add("Example/Success.txt",native/"Windows/Direct.txt")
    for k in ("Direct","Assembled","Clang","GCC"):
        require((native/"Windows"/(k+".txt")).read_bytes()==ok,k)
        add("Windows/"+k+".exe",native/"Windows"/(k+".exe"))
        if k in ("Direct","Assembled"):
            require((native/"Linux"/(k+".txt")).read_bytes()==ok,k)
            add("Linux/"+k,native/"Linux"/k)
    require(digest((inputs/"Init.tsv").read_bytes())==INDEX,"function index")
    add("Library.tsv",inputs/"Init.tsv")
    for k in ["Visit.txt","Calls.txt","Graph.json","LinuxGraph.json","SDK.json","Imports.json"]:
        add("Checks/"+k, native/k)
    require(digest((inputs/"Batches.json").read_bytes())==BATCH,"input boundaries")
    add("Batches.json",inputs/"Batches.json")
    blocks=json.loads(files["Batches.json"])
    require(len(blocks)==68 and blocks[-1]["end"]==33860,"batches")
    for i in range(33860):
        b = i//512 if i<8610 else 17 if i<8612 else 18 if i<8890 else 19+(i-8890)//512
        first = b*512 if b<17 else 8610 if b==17 else 8612 if b==18 else 8890+(b-19)*512
        require(first==blocks[b]["first"] and i<blocks[b]["end"],i)
    add("Results.json", results / "Results.json")
    require(digest(files["Results.json"])==RESULTS,"verified objects")
    require(files["Results.json"] == (linux / "Results.json").read_bytes(), "platform results")
    hashes = json.loads(files["Results.json"])["hashes"]
    lines = []
    for idx in range(68):
        code = f"{idx:03d}"
        key = f"C/C{code}.batch"
        add(key, inputs/Path(key).name)
        row = [code, digest(files[key])]
        require(blocks[idx]["file"]==Path(key).name and blocks[idx]["sha256"]==row[1],key)
        for target in ("coff", "elf"):
            for ext in ("obj", "asm"):
                name = target + code + "." + ext
                data = (results / name).read_bytes()
                require(digest(data) == hashes[name], name)
                row.append(hashes[name])
                if idx == 43 and ext == "asm":
                    add("Example/"+target+".s", list(unpack(data))[45])
        lines.append(" ".join(row))
    add("Batches.txt", ("\n".join(lines)+"\n").encode())
    add("Quick.txt", ("\n".join(lines[i] for i in (0,18,43,67))+"\n").encode())
    bodies=list(unpack(files["C/C043.batch"]))
    add("Example/Input.c", bodies[45])
    sample=parse(bodies[45].decode("ascii"))
    require(sample and sample[0]=="initialize_mathlib_Mathlib_Data_Nat_Basic" and
            len(sample[3])==10 and sample[3][:2]==["initialize_Init"]*2,"example")
    invalid=bodies[45].replace(b"lean_dec_ref(res);",b"lean_dec(res);",1)
    require(parse(invalid.decode("ascii")) is None,"invalid example")
    add("Example/Invalid.c", invalid)
    for name in ("Win7-Test.cmd", "Pick.cmd", "Linux.sh", "README.txt"):
        s = (template/name).read_text("utf8")
        checks = [f'call :check "{k.replace("/", chr(92))}" {digest(files[k])} || goto done'
                  for k in sorted(files) if (k.startswith("Windows/") or k.startswith("Example/") or k=="Linux/Init.field64")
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
    pins = json.loads((ROOT / "tests/init/kit/pins.json").read_bytes())
    require({k: digest(v) for k, v in files.items()} == pins, "unexpected input hashes")
    files["SHA256SUMS.txt"] = "".join(pins[k]+"  "+k+"\n" for k in sorted(files)).encode()
    require(len(set(k.lower() for k in files)) == len(files), "portable path collision")
    with zipfile.ZipFile(destination, "x") as z:
        for k in sorted(files):
            executable = k == "Linux.sh" or (k.startswith("Linux/") and not k.endswith(".field64"))
            f = zipfile.ZipInfo("LeanAsm-Init/"+k, (2027, 1, 1, 0, 0, 0))
            f.create_system = 3
            f.external_attr = (0o100755 if executable else 0o100644) << 16
            z.writestr(f, files[k], zipfile.ZIP_DEFLATED, compresslevel=6)
    print("PASS", len(files), destination.stat().st_size, digest(destination.read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in "win linux tools native inputs results inventory page destination".split():
        p.add_argument(key, type=Path)
    package(**vars(p.parse_args()))
