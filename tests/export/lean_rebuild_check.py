#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Cross-check the Windows rebuild profile against earlier assembly-only results."""
import argparse
import json
from pathlib import Path
import re
import shlex
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "windows"))
import lean_rebuild as kit
from link_assembly import hash_path, require


def references():
    packed = json.loads((HERE / "PACKED-WINDOWS.json").read_bytes())
    images = json.loads((ROOT / "tools/image-inputs.json").read_bytes())["windows"]
    meta = kit.profile()
    require(meta["modules"] == packed["source_sha256"] and packed["modules"] == 12120,
            "wrong module set")
    for key, h in images["metadata"].items():
        require(meta["inputs"][kit.RUNTIME + "/Metadata/" + key] == h, "different " + key)
    output = packed["identical_programs"].copy()
    output.update({"Native/" + k: v for k, v in packed["files"].items() if k.endswith((".o", ".a"))})
    output.update({"Support/" + k: v for k, v in images["archives"].values()})
    output.update({"Support/" + k: v for k, v in images["programs"].items()})
    require(len(output) == 25 and output == meta["products"], "different assembly reference")
    return output


def check_profile():
    output = references()
    meta = kit.profile()
    require(len(kit.controls(meta)) == 130 and list(kit.GROUPS.values())[0] == "lean",
            "bad driver or first program")
    source = kit.generate(meta)
    for key in ["sources:", "objects:", "programs:", "report_lean:", "report_all:"]:
        require(source.count(key) == 1, "missing table " + key)
    for name in kit.GROUPS.values():
        args = shlex.split(kit.response(name).decode("ascii"))
        require(args[:3] == ["-m", "i386pep", "-Bstatic"] and args[args.index("-o")+1] == name + ".exe"
                and "--no-insert-timestamp" in args and "--gc-sections" in args
                and all("@" not in k and "\\" not in k and (":" not in k or k == "-l:libunwind.a")
                        for k in args), "link options")
        used = [k for k in args if k.startswith(("Native/", "Support/"))]
        require(all(k in output for k in used) and sum(k.endswith(".a") for k in used) == 4
                and "Support/utf8.o" in used and (("../Plan/frontend.def" in args) == (name == "lean")),
                "library plan " + name)
        for key in args:
            if key.startswith("../Link/"):
                require(key[len("../Link/"):] in meta["tools"], "no " + key)
            if key.startswith("-l"):
                filename = key[3:] if key.startswith("-l:") else "lib" + key[2:] + ".a"
                require("lib/" + filename in meta["tools"], "missing library " + filename)
    for path in ("", "../test", "a\\b", "a//b", "abc:", "/abs", "AUX.txt", "a/CON",
                 "x/COM1.rsp", "dir/.", "NUL", "a@b", "a.exe.", "x"*129):
        try:
            kit.safe(path)
        except ValueError:
            continue
        raise AssertionError("accepted unsafe kit path " + path)
    print("4 archives, 12 objects, 9 executables and all link plans match prior assembly results")


def check_run(folder, *, lean_only=False):
    folder = folder.resolve(strict=True)
    require(re.fullmatch(r"Run-[0-9A-F]{8}-[0-9A-F]{8}", folder.name), "wrong output directory")
    lines = (folder / "MATCH.txt").read_text(encoding="ascii").splitlines()
    require(lines[0] == "LeanAsm Windows x64 / SHA-256 MATCH", "missing report")
    rows = [line.split("  ") for line in lines[1:]]
    items = {key: h for h, key in rows}
    expected = {key: h for key, h in references().items()
                if not lean_only or "/" in key or key == "lean.exe"}
    require(len(rows) == len(items) and items == expected, "wrong report entries")
    require({k.name for k in folder.glob("*.exe")} == {k for k in expected if k.endswith(".exe")},
            "wrong program set")
    for key, value in expected.items():
        f = (folder / key).resolve(strict=True)
        require(f.is_relative_to(folder) and hash_path(f) == value, "mismatch " + key)
    print("Matched", len(expected), "file digests from the new run", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kit", type=Path, help="optional fresh Lean-Rebuild folder before first use")
    p.add_argument("--run", type=Path, help="optional Run-* directory after rebuilding")
    p.add_argument("--lean-only", action="store_true")
    args = p.parse_args()
    check_profile()
    if args.kit:
        kit.verify(args.kit.resolve(strict=True))
    if args.run:
        check_run(args.run, lean_only=args.lean_only)
