#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build both Windows .field64 command drivers and the optional desktop UI."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from builder import HERE, options
from build import coff

ROOT = HERE.parent


def save(p, b):
    with p.open("xb") as f:
        f.write(b)


def command(directory, *args):
    subprocess.run(args, cwd=directory, stdin=subprocess.DEVNULL, check=True)


def build(out, view, linker, prefix="", inspect=False):
    out.mkdir()
    result = out / "bin"
    result.mkdir()
    save(result / "lean-fieldview.exe", view.read_bytes())
    stage = out / "obj"
    stage.mkdir()
    args = ['.section .rdata,"dr"']
    for label, flags in options(True).items():
        args.append(label + ": .asciz " + json.dumps(" ".join(flags)))
    names = dict(input_lean="Program.lean", input_s="Program.s", input_o="Program.o",
                 input_c="Program.c", direct_o="Direct.obj", listing="Program.disasm.txt")
    for label, name in names.items():
        args.append(label + ": .short " + ",".join(str(ord(c)) for c in name) + ",0")
    save(stage / "build-args.inc", ("\n".join(args) + "\n").encode("ascii"))
    # The older linker can link its own successor. The new profile adds
    # CopyFileW for staging a trusted file before launching a child tool.
    save(stage / "hash.s", ("\n".join(coff(ROOT / "mathlib4/sha256.s"))+"\n").encode())
    command(stage, prefix+"as", "--64", "--defsym", "WIN64=1", "-o", "hash.o", "hash.s")
    command(stage, prefix+"as", "--64", "--defsym", "FIELD_LINK=1", "-I", ROOT,
            "-o", "link.o", HERE / "lean-link.s")
    asm = result / "lean-fieldview.exe"
    for part in ["hash", "link"]:
        command(stage, asm, "dump", part+".o", part+".field.s")
        command(stage, asm, "build", part+".field.s", part+".back")
        if (stage / (part+".o")).read_bytes() != (stage / (part+".back")).read_bytes():
            raise ValueError(part)
    command(stage, linker, "--entry", "win_start", "lean-field-link.exe", "link.back", "hash.back")
    linker = stage / "lean-field-link.exe"
    command(stage, linker, "--expect", sha256(linker.read_bytes()).hexdigest(), "win_start",
            "relinked.exe", "link.back", "hash.back")
    save(result / linker.name, linker.read_bytes())
    tools = ["LeanFieldInspect"] if inspect else ["LeanFieldInspect", "LeanFieldBuild", "LeanFieldStudio"]
    for key in tools:
        dialog = key == "LeanFieldStudio"
        src = "studio.s" if dialog else "builder.s"
        defs = ["--defsym", "FIELD_DRIVER=1"]
        if key == "LeanFieldInspect":
            defs += ["--defsym", "INSPECT_ONLY=1"]
        obj = key + ".o"
        command(stage, prefix+"as", "--64", *defs, "-I", HERE, "-I", ROOT, HERE / src, "-o", obj)
        asm = result / "lean-fieldview.exe"
        command(stage, asm, "dump", obj, key+".s")
        command(stage, asm, "build", key+".s", key+".back")
        if (stage / obj).read_bytes() != (stage / (key+".back")).read_bytes():
            raise ValueError(key)
        filename = key + ".exe"
        if not dialog:
            profile = ["--win62"] if key == "LeanFieldBuild" else []
            command(stage, linker, *profile, "--entry", "win_start", filename, key+".back")
        else:
            for name in ["studio.rc", "application.manifest"]:
                save(stage / name, (HERE / name).read_bytes())
            command(stage, prefix+"windres", "--codepage=65001", "--target=pe-x86-64", "-DFIELD_DRIVER=1",
                    "-i", "studio.rc", "-O", "coff", "-o", "dialog.o")
            command(stage, asm, "dump", "dialog.o", "dialog.s")
            command(stage, asm, "build", "dialog.s", "dialog.back")
            if (stage / "dialog.o").read_bytes() != (stage / "dialog.back").read_bytes():
                raise ValueError("resource round trip")
            command(stage, prefix+"ld", "-m", "i386pep", "--subsystem", "windows:6.2",
                    "--major-os-version", "6", "--minor-os-version", "2",
                    "--no-insert-timestamp", "--dynamicbase", "--nxcompat", "--high-entropy-va",
                    "-s", "-e", "win_start", key+".back", "dialog.back", "-lkernel32", "-luser32",
                    "-lgdi32", "-lshell32", "-lcomdlg32", "-o", filename)
        save(result / filename, (stage / filename).read_bytes())
        if not dialog:
            text = subprocess.check_output([result / filename, "--help"], cwd=stage, timeout=60)
            if key.encode() not in text:
                raise ValueError("driver usage")
        print("PASS", filename, sha256((result / filename).read_bytes()).hexdigest(), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--view", type=Path, required=True)
    p.add_argument("--linker", type=Path, required=True)
    p.add_argument("--prefix", default="")
    p.add_argument("--inspect-only", action="store_true")
    a = p.parse_args()
    build(a.out.resolve(), a.view.resolve(strict=True), a.linker.resolve(strict=True), a.prefix, a.inspect_only)
