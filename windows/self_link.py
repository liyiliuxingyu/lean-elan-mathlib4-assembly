#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Package or consume a complete Windows assembly and PE link experiment."""
import argparse
from pathlib import Path
import re

import audit
from tool_images import (HERE, HASH, NAME, Rebuild, digest, export_files, invoke, programs,
                         require, write_kit)

KIT = "LeanAsm-Assembly-Build"
SEEDS = ("lean-assemble", "lean-object", "lean-link")


def read_programs(data):
    result = {}
    for row in data.decode("ascii").splitlines():
        h, filename = row.split("  ")
        require(HASH.fullmatch(h) and filename not in result and
                re.fullmatch(r"(bin|test|elan)/[A-Za-z0-9_-]{1,90}\.exe", filename), filename)
        result[filename] = h
    require(len(result) == 45, "expected 38 programs and 7 aliases")
    return result


class Native(Rebuild):
    count = 157

    def __init__(self, folder):
        super().__init__(folder)
        self.linker = self.folder / "bin/lean-link.exe"
        self.outputs = read_programs((self.folder / "PROGRAMS.txt").read_bytes())
        for stem in SEEDS:
            key = f"bin/{stem}.exe"
            path = self.folder / key
            require(path.resolve(strict=True).parent == self.folder / "bin"
                    and digest(path.read_bytes()) == self.outputs[key], key)

    def check_plan(self, layout):
        require((self.folder / "LINKS.tsv").read_bytes() == layout, "different link order")

    def link(self, out, path, entry, objects):
        invoke(self.linker, "--expect", self.outputs[path], entry, out / path, *objects)

    def check(self, out):
        require(programs(out, extra=True) == (self.folder / "PROGRAMS.txt").read_bytes(),
                "PE output hashes differ")
        print("Verified 38 native links and 7 Elan aliases without GNU binutils", flush=True)


def link_script(layout, hashes, objects):
    # Render only validated stems and full SHA-256 values into the batch file.
    rows = layout.decode("ascii").splitlines()
    require(len(rows) == 39 and rows[0] == "path\tentry\tobjects", "unexpected plan")
    lines = ["@echo off", "setlocal EnableExtensions DisableDelayedExpansion",
             "if not defined tools exit /b 1", "if not defined dest exit /b 1"]
    seen, inputs = set(), set()
    for row in rows[1:]:
        key, entry, units = row.split("\t")
        require(key in hashes and key not in seen, key)
        seen.add(key)
        require(entry in ("win_start", "export_entry"), entry)
        names = units.split(" ")
        require(1 <= len(names) <= 64, key)
        arguments = []
        group = ""
        for name in names:
            if name == "--group":
                require(not group, key)
                group = "?"
                arguments.append(name)
            elif group == "?":
                require(name in ("prop", "u64"), name)
                group = name
                arguments.append(name)
            elif name == "--end":
                require(group and arguments[-1].endswith('.o"'), key)
                group = ""
                arguments.append(name)
            else:
                require(name.endswith(".o") and NAME.fullmatch(name[:-2]) and name in objects, name)
                inputs.add(name)
                arguments.append(f'"%dest%\\obj\\{name}"')
        require(not group, key)
        args = " ".join(arguments)
        target = key.replace("/", "\\")
        line = f'"%tools%\\lean-link.exe" --expect {hashes[key]} {entry} "%dest%\\{target}" {args}'
        require(len(line) + len(names)*48 < 7900, "link command too long")
        lines += [f"echo Linking {target}", line + " || exit /b 1"]
    require(inputs == objects, "unused or unavailable inputs")
    aliases = sorted(hashes.keys() - seen)
    require(len(aliases) == 7 and "elan/elan.exe" in seen, "Elan aliases")
    for name in aliases:
        require(name.startswith("elan/") and hashes[name] == hashes["elan/elan.exe"], name)
        out = name.replace("/", "\\")
        lines += [f'if exist "%dest%\\{out}" exit /b 1',
                  f'copy /b "%dest%\\elan\\elan.exe" "%dest%\\{out}" >nul || exit /b 1',
                  f'fc.exe /b "%dest%\\elan\\elan.exe" "%dest%\\{out}" >nul || exit /b 1']
    return ("\r\n".join(lines + ["exit /b 0"]) + "\r\n").encode("ascii")


def package(args):
    root = args.build.resolve(strict=True)
    files = export_files(root, args.scratch, extra=True)
    hashes = read_programs(files["PROGRAMS.txt"])
    report = audit.audit(root)
    require("PASS: 45 binaries" in report, "unexpected reference audit")
    files["Win7-Outputs.txt"] = report.replace("\n", "\r\n").encode("ascii")
    layout = (root / "LINKS.tsv").read_bytes()
    files["LINKS.tsv"] = layout
    objects = {Path(k).stem + ".o" for k in files if k.startswith("Sources/")}
    files["Link-All.cmd"] = link_script(layout, hashes, objects)
    for key, path, encoding in (("Win7-Test.cmd", "Assembly-Test.cmd", "ascii"),
                                ("README.txt", "Assembly-Build.txt", "utf-8-sig")):
        files[key] = (HERE / path).read_text("utf-8").replace("\n", "\r\n").encode(encoding)
    files["Mix.lean"] = (HERE.parent / "examples/Mix.lean").read_bytes()
    files["Mix5.lean"] = files["Mix.lean"].replace(b"* 3 ", b"* 5 ")
    require(files["Mix.lean"] != files["Mix5.lean"], "missing multiplier")
    for key, value in (("Mix", 22), ("Mix5", 32), ("Fib", 55)):
        files["Expected/" + key + ".txt"] = f"{value}\n".encode("ascii")
    write_kit(args.out, KIT, files)
    print("Verified 157 native objects and 45 program hashes.", len(files), "files",
          digest(args.out.read_bytes()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("build", "scratch", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    package(parser.parse_args())
