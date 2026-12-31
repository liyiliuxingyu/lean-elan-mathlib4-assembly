#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the two GUI profiles and their assembly resource compiler and linker."""
import argparse
from hashlib import sha256
from pathlib import Path

from build_field_studio import HERE, ROOT, build, command, save


def equal(a, b):
    if a.read_bytes() != b.read_bytes():
        raise ValueError(f"different bytes in {a} and {b}")


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def compile_all(out, view, bootstrap, prefix="", reference=False):
    # This builds the inspection CLI without invoking either windres or ld.
    build(out, view, bootstrap, prefix, inspect=True)
    obj = out / "obj"
    tools = out / "bin"
    asm = tools / "lean-fieldview.exe"
    link = tools / "lean-gui-link.exe"
    rc = tools / "lean-dialog.exe"

    def run(*args):
        command(obj, *args)

    def roundtrip(name):
        run(asm, "dump", name+".o", name+".s")
        run(asm, "build", name+".s", name+".back")
        equal(obj / (name+".o"), obj / (name+".back"))

    def assemble(name, src, *definitions):
        flags = [x for d in definitions for x in ("--defsym", d+"=1")]
        run(prefix+"as", "--64", *flags, "-I", HERE, "-I", ROOT, HERE / src, "-o", name+".o")
        roundtrip(name)

    assemble("gui-link", "lean-link.s", "FIELD_LINK", "GUI_LINK")
    run(bootstrap, "--entry", "win_start", link, "gui-link.back", "hash.back")
    run(link, "--expect", digest(link), "win_start", "Self.exe", "gui-link.back", "hash.back")
    equal(link, obj / "Self.exe")
    assemble("dialog-tool", "lean-dialog.s", "WIN64")
    run(link, "--entry", "win_start", rc, "dialog-tool.back")
    assemble("LeanFieldBuild", "builder.s", "FIELD_DRIVER")
    run(link, "--win62", "--entry", "win_start", tools / "LeanFieldBuild.exe", "LeanFieldBuild.back")
    run(link, "--expect", digest(tools / "LeanFieldInspect.exe"),
        "win_start", "Inspect.exe", "LeanFieldInspect.back")
    equal(tools / "LeanFieldInspect.exe", obj / "Inspect.exe")
    save(obj / "application.manifest", (HERE / "application.manifest").read_bytes())
    for name, dialog, version in [("LeanFieldDesk", "object", 1), ("LeanFieldStudio", "studio", 2)]:
        modern = version == 2
        defs = ["FIELD_DRIVER", "GUI_DRIVER"]
        if not modern:
            defs.append("OBJECT_DESK")
        assemble(name, "studio.s", *defs)
        save(obj / (dialog+".rc"), (HERE / (dialog+".rc")).read_bytes())
        run(rc, "--field", dialog+".rc", "application.manifest", dialog+".o")
        roundtrip(dialog)
        exe = tools / (name+".exe")
        run(link, "--gui6"+str(version), "--entry", "win_start", exe, name+".back", dialog+".back")
        if reference:
            run(prefix+"windres", "--codepage=65001", "--target=pe-x86-64", "-DFIELD_DRIVER=1",
                "-i", dialog+".rc", "-O", "coff", "-o", dialog+".gnu.o")
            equal(obj / (dialog+".o"), obj / (dialog+".gnu.o"))
            flags = (["--high-entropy-va"] if modern else
                     ["--stack", "33554432,4194304", "--disable-high-entropy-va"])
            run(prefix+"ld", "-m", "i386pep", "--subsystem", "windows:6."+str(version),
                "--major-os-version", "6", "--minor-os-version", str(version), *flags,
                "--no-insert-timestamp", "--dynamicbase", "--nxcompat", "-s", "-e", "win_start",
                name+".o", dialog+".gnu.o", "-lkernel32", "-luser32", "-lgdi32", "-lshell32",
                "-lcomdlg32", "-o", name+".gnu.exe")
            equal(exe, obj / (name+".gnu.exe"))
        print("PASS", name, digest(exe), flush=True)
    for path in (link, rc):
        print("PASS", path.name, digest(path), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--view", type=Path, required=True)
    p.add_argument("--linker", type=Path, required=True)
    p.add_argument("--prefix", default="")
    p.add_argument("--reference", action="store_true", help="also compare against GNU windres and ld")
    a = p.parse_args()
    compile_all(a.out.resolve(), a.view.resolve(strict=True), a.linker.resolve(strict=True),
                a.prefix, a.reference)
