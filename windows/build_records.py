#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the experimental dependent record checker and verify its native link against GNU ld."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import subprocess
import build


def check(ok, message):
    if not ok:
        raise ValueError(message)


def write(file, contents):
    with file.open("xb") as out:
        out.write(contents)


def make(base, out, view=None, stress=False, prefix="", rules=False, defaults=False, depth=False):
    if depth:
        defaults = True
    base = base.resolve(strict=True)
    linker = base / "bin/lean-link.exe"
    baseline = base / "bin/lean-v5-check.exe"
    with (base / "LINKS.tsv").open(encoding="ascii", newline="") as f:
        row, = [r for r in csv.DictReader(f, delimiter="\t") if r["path"] == "bin/lean-v5-check.exe"]
    names = row["objects"].split()
    expected = ["windows-system.o", "lean4-cache-check-CACHE_V5.o"]
    expected += ["mathlib4-" + t + "-CACHE_V5.o"
                 for t in ("olean_read", "olean_term_data", "olean_index", "olean_search_path")]
    expected += ["mathlib4-catalog_input.o", "mathlib4-catalog_memory.o"]
    expected += ["lean4-" + t + ".o" for t in build.RUNTIME.split()]
    check(names == list(dict.fromkeys(expected)) and row["entry"] == "win_start", "unexpected link order")
    if view is not None:
        view = view.resolve(strict=True)
    out = out.resolve()
    out.mkdir(parents=True)
    obj = out / "obj"
    obj.mkdir()
    cache = obj / "source.s"
    core = obj / "core.s"
    for generated, stem in ((cache, "cache-check"), (core, "core-check")):
        write(generated, ("\n".join(build.coff(build.ROOT / ("lean4/" + stem + ".s"))) + "\n").encode())

    def run(*args):
        subprocess.run(list(map(str, args)), check=True, cwd=obj, stdin=subprocess.DEVNULL)

    def assemble(stem, *defs, source=cache):
        path = obj / (stem + ".o")
        flags = [x for d in ["WIN64=1", *([] if source != cache else ["CACHE_V5=1"]), *defs] for x in ("--defsym", d)]
        run(prefix + "as", "--64", "-I", build.ROOT / "mathlib4", "-I", build.WIN, "-I", build.ROOT,
            *flags, "-o", path, source)
        return path

    def ref_link(exe, sources):
        run(prefix + "ld", "-m", "i386pep", "--subsystem", "console:6.1", "--major-os-version", "6",
            "--minor-os-version", "1", "--stack", "33554432,4194304", "--no-insert-timestamp",
            "--dynamicbase", "--nxcompat", "--disable-high-entropy-va", "-s", "-e", "win_start",
            "-o", exe, *sources, "-lkernel32", "-lshell32", "-lbcrypt")

    def equal(right, left):
        data = left.read_bytes()
        check(right.read_bytes() == data, f"mismatch in {right.name}")
        return sha256(data).hexdigest()

    plain = assemble("plain")
    old = [base / "obj" / k for k in names]
    equal(plain, old[1])
    run(linker, "--entry", "win_start", obj / "Original.exe", *old)
    print("PASS original checker", equal(obj / "Original.exe", baseline))
    ncore = names.index("lean4-core-check.o")
    equal(assemble("plain-core", source=core), old[ncore])
    extra_core = ["EXTEND_DEPTH=1"] if depth else []
    extended = assemble("structure-core", "STRUCTURE_CHECK=1", *extra_core, source=core)
    if depth:
        edges = assemble("depth-edges", source=build.ROOT / "tests/v5/DepthCheck.s")
        probe = out / "depth-edges.exe"
        ref_link(probe, [edges])
        run(probe)
        print("PASS 67 depth walk cases")
    program = "lean-v5-depth" if depth else "lean-v5-defaults" if defaults else "lean-v5-rules" if rules else "lean-v5-records"
    extra_defs = ["STRUCTURE_ELIM=1"] if rules or defaults else []
    if defaults:
        extra_defs.append("STRUCTURE_DEFAULT=1")
        sha_source = obj / "sha.s"
        write(sha_source, ("\n".join(build.coff(build.ROOT / "mathlib4/sha256.s")) + "\n").encode())
        sha = assemble("sha", source=sha_source)
        equal(sha, base / "obj/mathlib4-sha256.o")
        old.append(sha)
    variants = [("", [])]
    if stress:
        variants += [("-small", ["XC_MAX=1", "XC_BUCKETS=1", "DC_MAX=0"]), ("-collide", ["XC_BUCKETS=1", "DC_BUCKETS=1"])]
    for tag, options in variants:
        target = out / (program + tag + ".exe")
        sources = list(old)
        sources[1] = assemble("records" + tag, "SHARE_EXPR=1", "STRUCTURE_CHECK=1", *extra_defs, *options)
        sources[ncore] = extended
        ref = obj / ("GNU" + tag + ".exe")
        ref_link(ref, sources)
        if view and not tag:
            fields = out / "Windows"
            fields.mkdir()
            rebuilt = []
            table = ["number\tobject\tsha256"]
            for i, item in enumerate(sources):
                index = f"{i:03d}"
                text = fields / (index + ".s")
                back = obj / (index + ".o")
                run(view, "dump", item, text)
                run(view, "build", text, back)
                table.append(f"{index}\t{item.name}\t{equal(back, item)}")
                rebuilt.append(back)
            write(fields / "Objects.tsv", ("\n".join(table) + "\n").encode())
            sources = rebuilt
            print("PASS field reassembly", len(rebuilt))
        run(linker, "--entry", "win_start", target, *sources)
        print("PASS", target.name, equal(target, ref))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True, help="build.py --tests --with-linker output")
    parser.add_argument("--out", type=Path, required=True, help="new destination")
    parser.add_argument("--prefix", default="")
    parser.add_argument("--view", type=Path, help="lean-fieldview.exe for a full object reassembly")
    parser.add_argument("--stress", action="store_true", help="also build the one-slot and one-bucket controls")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--depth", action="store_true", help="build the bounded saturated-depth checker")
    selection.add_argument("--defaults", action="store_true", help="build the default annotation checker")
    selection.add_argument("--rules", action="store_true", help="build the structure recursor checker")
    make(**vars(parser.parse_args()))
