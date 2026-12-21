#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Produce target-specific archives and a linked test using physical input copies."""
import argparse
import csv
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from assembly_export import Builder, TRIPLE, require
from bundle_export import NAME, bundle, verify
import export_sdk
from verify_export import paired

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = {
    "sdk": ["Init", "Init.Prelude", "Init.Core", "Init.Data.Array.Basic", "Init.Data.UInt.Basic"],
    "mathlib": ["Mathlib.Data.Nat.Pairing", "Mathlib.Data.Char", "Mathlib.Data.UInt",
                "Mathlib.Data.Bool.Basic", "Mathlib.Data.Nat.Bits"],
}


def reuse(builder, destination):
    old = verify(destination)
    require(old["kind"] == builder.kind and old["configuration"] == builder.config,
            f"different configuration in {destination.name}. Use a new --out.")
    with zipfile.ZipFile(destination) as z:
        rows = list(csv.DictReader(io.StringIO(z.read("INDEX.tsv").decode()), delimiter="\t"))
    require([r["module"].replace(".", "/") for r in rows] == builder.keys, "different module set")
    for key, row in zip(builder.keys, rows):
        _, metadata = builder.inputs(key)
        require(builder.catalog[key][0] == row["package"] and
                all(row[k] == metadata[k] for k in ("lean_sha256", "c_sha256")),
                f"changed inputs for {key}. Use a new --out.")


def perform(opts):
    out = opts.out.resolve()
    roots = (opts.mathlib.resolve(strict=True), opts.toolchain.resolve(strict=True),
             opts.clang_dir.resolve(strict=True))
    for src in roots:
        require(not out.is_relative_to(src) and not src.is_relative_to(out),
                "keep --out and the input copies separate")
    sdk = out / "sdk-sources"
    export_sdk.export(roots[1], sdk, opts.jobs, SAMPLE["sdk"] if opts.sample else None, opts.timeout)
    trees = {"sdk": sdk, "mathlib": roots[0]}
    if not opts.sample:
        trees["packages"] = roots[0]
    platforms = list(TRIPLE) if opts.platform == "both" else [opts.platform]
    archives = {}
    for platform in platforms:
        for kind, src in trees.items():
            config = argparse.Namespace(mathlib=None, packages=None, sdk_tree=None, toolchain=roots[1],
                                        clang_dir=roots[2], out=out / "cache", timeout=opts.timeout,
                                        platform=platform, module=SAMPLE[kind] if opts.sample else None)
            setattr(config, "sdk_tree" if kind == "sdk" else kind, src)
            builder = Builder(config)
            name = ("Sample-" if opts.sample else "") + NAME[kind] + "-" + platform.title() + "-x64"
            dest = out / (name + ".zip")
            if dest.exists():
                reuse(builder, dest)
            else:
                builder.build(opts.jobs)
                bundle(builder, dest)
            archives[platform, kind] = dest
        demo = out / platform / ("LeanMathCheck.exe" if platform == "windows" else "LeanMathCheck")
        command = [sys.executable, "-B", ROOT / "tests/export/link.py",
                   "--sdk", archives[platform, "sdk"], "--mathlib", archives[platform, "mathlib"],
                   "--clang-dir", roots[2]]
        if opts.kernel32:
            command += ["--kernel32", opts.kernel32.resolve(strict=True)]
        if not demo.exists():
            command += ["--output", demo]
            subprocess.run(command, check=True, stdin=subprocess.DEVNULL)
        else:
            with tempfile.TemporaryDirectory(dir=out) as td:
                rebuilt = Path(td) / demo.name
                subprocess.run([*command, "--output", rebuilt], check=True, stdin=subprocess.DEVNULL)
                require(demo.read_bytes() == rebuilt.read_bytes(), f"existing binary differs: {demo}")
            print("Verified existing executable:", demo)
    if len(platforms) == 2:
        for kind in trees:
            paired(archives["windows", kind], archives["linux", kind])
    print("Ready:", out)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--platform", choices=[*TRIPLE, "both"], required=True)
    ap.add_argument("--toolchain", type=Path, required=True, help="copied Lean toolchain for this host")
    ap.add_argument("--mathlib", type=Path, required=True, help="copied Mathlib including Lake C output")
    ap.add_argument("--clang-dir", type=Path, required=True, help="Clang and LLVM bin directory")
    ap.add_argument("--kernel32", type=Path, help="MinGW libkernel32.a for Windows tests")
    ap.add_argument("--out", type=Path, required=True, help="separate work and release directory")
    ap.add_argument("--sample", action="store_true", help="five SDK and five Mathlib modules only")
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--timeout", type=int, default=1800)
    opts = ap.parse_args()
    if not 1 <= opts.jobs <= 16 or opts.timeout <= 0:
        ap.error("use 1 to 16 jobs and a positive timeout")
    perform(opts)


if __name__ == "__main__":
    main()
