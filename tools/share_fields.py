#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Export the sharing checker, treating every runtime archive member as an object."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess


def check(value, message):
    if not value:
        raise ValueError(message)


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def export(runtime, inputs, ar, ld, records=False, rules=False, defaults=False, depth=False):
    view, linker = runtime / "lean-fieldview", runtime / "lean-link-elf"
    output = runtime / ("depth-fields" if depth else "defaults-fields" if defaults else "rules-fields" if rules else "records-fields" if records else "share-fields")
    output.mkdir()
    restored = output / "assembled"
    restored.mkdir()
    table = ["group\tnumber\tobject\tsha256"]

    def invoke(*cmd):
        subprocess.run(cmd, check=True, stdin=subprocess.DEVNULL)

    def part(src, group):
        check(re.fullmatch(r"[a-zA-Z0-9_.-]+\.o", src.name), src)
        index = f"{len(table)-1:03d}"
        text, back = output / (index + ".s"), restored / src.name
        invoke(view, "dump", src, text)
        invoke(view, "build", text, back)
        check(src.read_bytes() == back.read_bytes(), src)
        table.append(f"{group}\t{index}\t{src.name}\t{digest(src)}")
        return back

    *objects, archive = inputs
    expected = "liblean-asm-depth.a" if depth else "liblean-asm-records.a" if records or rules or defaults else "liblean-asm-standalone.a"
    check(archive.name == expected and len(objects) == (8 if defaults or depth else 7), "link order")
    direct = [part(src, "direct") for src in objects]
    original = output / "members"
    original.mkdir()
    names = subprocess.check_output([ar, "t", archive]).decode("ascii").splitlines()
    check(len(names) == len(set(names)) > 0, "duplicate member")
    members = []
    for name in names:
        check(re.fullmatch(r"[a-zA-Z0-9_.-]+\.o", name), name)
        file = original / name
        with file.open("xb") as f:
            subprocess.run([ar, "p", archive, name], stdout=f, check=True)
        members.append(part(file, "archive"))
    library = output / archive.name
    invoke(linker, "--archive-expect", digest(archive), library, *members)
    check(archive.read_bytes() == library.read_bytes(), "runtime archive")
    # The project linker emits a stripped image. Keep the full debug symbols in
    # the regular build and use GNU ld with matching options for this comparison.
    ref = output / "Reference"
    invoke(ld, "-m", "elf_x86_64", "-static", "--no-undefined", "-e", "_start",
           "--build-id=none", "-s", "-o", ref, *inputs)
    exe = output / "Rebuilt"
    invoke(linker, "--expect", digest(ref), "_start", exe, *direct, library)
    check(exe.read_bytes() == ref.read_bytes(), "executable")
    with (output/"Objects.tsv").open("xb") as log:
        log.write(("\n".join(table)+"\n").encode())
    print("PASS static ELF", "depth" if depth else "defaults" if defaults else "recursors" if rules else "records" if records else "sharing checker", len(table) - 1, digest(exe))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    variants = parser.add_mutually_exclusive_group()
    variants.add_argument("--records", action="store_true")
    variants.add_argument("--depth", action="store_true")
    variants.add_argument("--defaults", action="store_true")
    variants.add_argument("--rules", action="store_true")
    parser.add_argument("--ar", default="ar")
    parser.add_argument("--ld", default="ld")
    parser.add_argument("runtime", type=Path)
    parser.add_argument("inputs", type=Path, nargs="+")
    export(**vars(parser.parse_args()))
