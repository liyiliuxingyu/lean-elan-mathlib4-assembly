#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Pack two native closure application compilers, their field descriptions and the offline function corpus."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tests/apply"))
from verify_apply import INDEX, unpack, digest, parse, require
from apply_catalog import RESULTS


def assets(win, linux, tools, native, inputs, results, inventory):
    files = {}
    def add(key, b):
        require(key not in files and re.fullmatch("[a-zA-Z0-9/_+.-]+", key) and ".." not in key, key)
        files[key] = b.read_bytes() if isinstance(b, Path) else b

    template = ROOT/"tests/apply/kit"
    add("LICENSE", ROOT / "LICENSE")
    for k in ("lean-c-apply.s","apply-parse.inc","apply-code.inc","apply-object.inc","c-driver.inc","c-syntax.inc",
              "call-instructions.inc","call-object.inc"):
        add("Source/lean4/"+k, ROOT / "lean4" / k)
    for k in ("Live.c","ApplyTest.s","live_apply.py","trace_apply.py","verify_live.py",
              "verify_apply.py","cases_apply.py","run_apply.py","groups_apply.py","inspect_apply.py",
              "limits_apply.py"):
        add("Source/tests/apply/"+k,ROOT/"tests/apply"/k)
    for k in ("call/cases_call.py","leaf/cases.py","leaf/native.py","leaf/verify.py","init/verify_image.py"):
        add("Source/tests/"+k,ROOT/"tests"/k)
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
    add("Windows/lean-c-apply.exe", win / "lean-c-apply.exe")
    add("Windows/Apply.field64", win / "Apply.field64")
    add("Linux/lean-c-apply", linux / "lean-c-apply")
    add("Linux/Apply.field64", linux / "Apply.s")
    for i in range(5):
        key = f"{i:02d}"
        expected = (native/"Windows"/("Success"+key+".txt")).read_bytes()
        require(expected.startswith(b"PASS ") and expected.endswith(b"cold releases\n"), key)
        add("Example/Success"+key+".txt",expected)
        for k in ("Direct","Recovered","Clang","GCC"):
            add("Windows/"+k+key+".exe",native/"Windows"/(k+key+".exe"))
            if k in ("Direct","Recovered"):
                add("Linux/"+k+key,native/"Linux"/(k+key))
    require(digest((inputs/"Apply.tsv").read_bytes())==INDEX,"function index")
    add("Library.tsv",inputs/"Apply.tsv")
    add("Stats.json",inputs/"Stats.json")
    for group in ("Windows","Linux"):
        for k in ("Verified.tsv","Results.json"):
            add("Evidence/"+group+"/"+k,native/group/k)
    add("Results.json", results / "Results.json")
    require(digest(files["Results.json"])==RESULTS,"verified objects")
    require(files["Results.json"] == (linux / "Results.json").read_bytes(), "platform results")
    hashes = json.loads(files["Results.json"])["hashes"]
    lines = []
    for idx in range(19):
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
                if idx == 6 and ext == "asm":
                    add("Example/"+target+".s", list(unpack(data))[218])
        lines.append(" ".join(row))
    add("Batches.txt", ("\n".join(lines)+"\n").encode())
    add("Quick.txt", ("\n".join(lines[i] for i in (0,6,18))+"\n").encode())
    bodies=list(unpack(files["C/C006.batch"]))
    add("Example/Input.c", bodies[218])
    sample=parse(bodies[218])
    require(sample and sample[0]=="lp_mathlib_translate___redArg" and sample[1]==4 and
            [a[0] for a in sample[2]]==["get","inc","dec_ref","apply","apply","return"],"example")
    invalid=bodies[218].replace(b"lean_inc(v_toSub_5_);",b"")
    require(parse(invalid) is None,"dangling field example")
    add("Example/Invalid.c", invalid)
    for name in ("Win7-Test.cmd", "Pick.cmd", "Linux.sh", "README.txt"):
        s = (template/name).read_text("utf8")
        checks = [f'call :check "{k.replace("/", chr(92))}" {digest(files[k])} || goto done'
                  for k in sorted(files) if (k.startswith("Windows/") or k.startswith("Example/") or k=="Linux/Apply.field64")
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
    pins = json.loads((ROOT / "tests/apply/kit/pins.json").read_bytes())
    require({k: digest(v) for k, v in files.items()} == pins, "unexpected input hashes")
    files["SHA256SUMS.txt"] = "".join(pins[k]+"  "+k+"\n" for k in sorted(files)).encode()
    require(len(set(k.lower() for k in files)) == len(files), "portable path collision")
    with zipfile.ZipFile(destination, "x") as z:
        for k in sorted(files):
            executable = k == "Linux.sh" or (k.startswith("Linux/") and not k.endswith(".field64"))
            f = zipfile.ZipInfo("LeanAsm-Apply/"+k, (2027, 1, 2, 0, 0, 0))
            f.create_system = 3
            f.external_attr = (0o100755 if executable else 0o100644) << 16
            z.writestr(f, files[k], zipfile.ZIP_DEFLATED, compresslevel=6)
    print("PASS", len(files), destination.stat().st_size, digest(destination.read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in "win linux tools native inputs results inventory page destination".split():
        p.add_argument(key, type=Path)
    package(**vars(p.parse_args()))
