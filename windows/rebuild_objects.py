#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Recreate a Windows or Linux assembly export on Windows using only regenerated C inputs.

Use --ready-only during a rebuild to populate the object cache. The final
run checks the completed stage and every entry of the new module index.
"""
import argparse
import csv
import io
import json
import os
from pathlib import Path
import re
import sys
import time
import zipfile

from rebuild_sdk import digest, hash_path, record, require, resource_failure, stable, wait_memory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from assembly_export import Builder, ToolError
from bundle_export import FILES, bundle, verify


COUNTS = {"sdk": 2890, "packages": 427, "mathlib": 8803}
NAMES = {"sdk": "LeanSDK", "packages": "Packages", "mathlib": "Mathlib"}


class Regenerated(Builder):
    def __init__(self, *args, reserve_mib=0, **kwargs):
        self.reserve_mib = reserve_mib
        super().__init__(*args, **kwargs)

    def c_file(self, key):
        return self.root.parent / "ir" / (key + ".c")

    def run(self, cwd, *argv):
        for attempt in range(3):
            wait_memory(self.reserve_mib)
            try:
                return super().run(cwd, *argv)
            except ToolError as exc:
                code = exc.returncode
                if attempt == 2 or not resource_failure(code, exc.diagnostic):
                    raise
            except OSError as exc:
                code = getattr(exc, "winerror", None)
                if attempt == 2 or code not in (8, 14, 1455):
                    raise
            print("Retrying", Path(argv[0]).name, "after error", code, flush=True)
            time.sleep(8)


def check_product(meta, row):
    """Compare each generated or cached output against the independent reference."""
    mod = row["module"]
    require(meta["module"] == mod and meta["init"] == row["initializer"] and
            meta["lean_sha256"] == row["lean_sha256"] and meta["c_sha256"] == row["c_sha256"]
            and meta["direct_sha256"] == row["direct_sha256"] == row["object_sha256"],
            "different source or direct object: " + mod)
    expected = {ext: [int(row[name + "_bytes"]), row[name + "_sha256"]]
                for ext, name in FILES.items() if ext not in (".lean", ".c")}
    require(meta["files"] == expected, "assembly, object or disassembly changed: " + mod)


def check_products(builder, refs):
    # Check every payload, including cache hits skipped by the batch frontend.
    # An existing export ZIP must not hide a damaged or stale cache entry.
    for key in builder.keys:
        _, expected = builder.inputs(key)
        meta, _ = builder.read_cache(key, expected)
        check_product(meta, refs[key.replace("/", ".")])


def inventory(archive, kind, platform="windows"):
    with zipfile.ZipFile(archive) as z:
        meta = json.loads(z.read("BUILD.json"))
        buf = z.read("INDEX.tsv")
    require(meta["platform"] == platform and meta["kind"] == kind
            and digest(buf) == meta["index_sha256"], "wrong reference: " + kind)
    rows = list(csv.DictReader(io.StringIO(buf.decode()), delimiter="\t"))
    refs = {r["module"]: r for r in rows}
    require(len(rows) == len(refs) == COUNTS[kind] and
            all(re.fullmatch(r"[\w']+(\.[\w']+)*", k) and re.fullmatch(r"[\w-]+", v["package"])
                for k, v in refs.items()), "incorrect catalog")
    require(sum(meta["counts"].values()) == len(rows), "incorrect package counts")
    return meta, refs


def put(path, data, root):
    require(path.resolve().is_relative_to(root), "external stage file")
    if path.exists():
        require(path.read_bytes() == data, "changed stage copy: " + path.name)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(data)


def licenses(archive, meta, out):
    """Copy the attribution files from the source archive, never object code."""
    with zipfile.ZipFile(archive) as z:
        for key, checksum in meta["extra"].items():
            if not key.startswith("LICENSES/"):
                continue
            parts = key.split("/")
            require(len(parts) == 3 and re.fullmatch(r"[\w-]+", parts[1])
                    and parts[2] in ("LICENSE", "LICENSES", "NOTICE", "NOTICE.txt"),
                    "unexpected license path")
            if parts[1] == "lean4":
                continue
            data = z.read(key)
            require(digest(data) == checksum, "damaged attribution " + key)
            put(out / "sources" / parts[1] / parts[2], data, out)


def stage_sources(stage, refs, partial, kind, out):
    listing, stamps = {}, {}
    for mod, row in refs.items():
        stamp = stage / "state" / (mod + ".json")
        if partial and not stamp.is_file():
            continue
        state = json.loads(stamp.read_bytes())
        key = mod.replace(".", "/")
        lean = stage / "src" / (key + ".lean")
        c = stage / "ir" / (key + ".c")
        require(lean.resolve().is_relative_to(stage) and c.resolve().is_relative_to(stage)
                and hash_path(lean) == row["lean_sha256"]
                and hash_path(c) == state["hashes"][".c"] == row["c_sha256"],
                "source or regenerated C differs: " + mod)
        stamps[mod] = digest(stable(state))
        package = row["package"]
        if kind == "sdk":
            require(package == "lean4", "unexpected SDK origin")
            listing[key] = (package, stage / "src")
        else:
            folder = out / "sources" / package
            put(folder / (key + ".lean"), lean.read_bytes(), out)
            listing[key] = (package, folder)
    require(listing, "no completed modules")
    if not partial:
        report = json.loads((stage / "RESULT.json").read_bytes())
        # One combined source stage supplies both package and Mathlib exports.
        total = COUNTS["sdk"] if kind == "sdk" else COUNTS["packages"] + COUNTS["mathlib"]
        all_stamps = {p.stem: digest(stable(json.loads(p.read_bytes())))
                      for p in (stage / "state").glob("*.json")}
        require(report["rebuilt"] == report["matched_c"] == report["modules"] == total
                and not (report["failed"] or report["blocked"] or report["changed_c"])
                and len(all_stamps) == total and report["build_root"] == digest(stable(all_stamps))
                and stamps.items() <= all_stamps.items(), "incomplete or changed rebuild")
    return listing


def check_sources(windows, target):
    fields = ("package", "lean_sha256", "c_sha256", "initializer")
    require(windows.keys() == target.keys(), "different source module set")
    for mod, row in windows.items():
        require(all(row[k] == target[mod][k] for k in fields), "different source module: " + mod)


def objects(args):
    require(os.name == "nt" and 1 <= args.jobs <= 16, "use Windows and 1 to 16 workers")
    require(0 <= args.reserve_mib <= 1048576 and args.timeout > 0, "invalid resource limit")
    kind, = [k for k in COUNTS if getattr(args, k) is not None]
    reference = getattr(args, kind).resolve(strict=True)
    stage = args.stage.resolve(strict=True)
    out = args.out.resolve()
    for path in (stage, args.toolchain.resolve(), args.clang_dir.resolve().parent):
        require(not out.is_relative_to(path), "keep the output separate from inputs")
    state = json.loads((stage / "STAGE.json").read_bytes())
    meta, refs = inventory(reference, kind, args.platform)
    if args.platform == "linux":
        require(args.windows_reference, "provide the Windows source-stage reference")
        base = args.windows_reference.resolve(strict=True)
        windows_meta, windows = inventory(base, kind)
        check_sources(windows, refs)
    else:
        require(not args.windows_reference, "--windows-reference is for Linux targets")
        base, windows_meta = reference, meta
    if kind == "sdk":
        require(state["archive"] == hash_path(base) and
                state["compiler"] == hash_path(stage / "bin/lean.exe"), "wrong SDK or compiler")
    else:
        require(state["sources"][kind] == windows_meta["index_sha256"], "different input snapshot")
        licenses(reference, meta, out)
    listing = stage_sources(stage, refs, args.ready_only, kind, out)
    # An explicit catalog avoids discovering modules through any stock .olean files.
    options = argparse.Namespace(sdk_tree=None, mathlib=None, packages=None,
                                 toolchain=args.toolchain, out=out, clang_dir=args.clang_dir,
                                 platform=args.platform, timeout=args.timeout)
    setattr(options, "sdk_tree" if kind == "sdk" else kind, stage / "src")
    wait_memory(args.reserve_mib)
    builder = Regenerated(options, modules=listing, toolchain_id=meta["configuration"]["toolchain"],
                          reserve_mib=args.reserve_mib)
    require(builder.config == meta["configuration"], "reference Clang or headers differ")
    if args.llvm:
        from batch_objects import build
        build(builder, refs, args.llvm, args.jobs, args.batch_size if args.batch_size is not None else 12)
    else:
        require(args.batch_size is None, "--batch-size requires --llvm")
        builder.build(args.jobs)
    check_products(builder, refs)
    if args.ready_only:
        print("Partial cache populated. Rerun without --ready-only after the source rebuild.")
        return
    archive = out / (NAMES[kind] + "-" + args.platform.capitalize() + "-x64.zip")
    require(archive.resolve() != reference, "use a separate output archive")
    actual = verify(archive) if archive.exists() else bundle(builder, archive)
    require(actual == meta, "recompiled module, license or symbol index differs from the reference")
    checksum = hash_path(archive)
    record(out / "RECOMPILED.json", dict(inputs=state, kind=kind, modules=len(refs), archive=checksum,
           identical_zip=(checksum == hash_path(reference)), index=actual["index_sha256"],
           public_functions=actual["public_functions"], total_bytes=actual["total_bytes"]))
    print("Verified all", len(refs), "regenerated", kind, "modules,", checksum, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("stage", "toolchain", "clang-dir", "out"):
        parser.add_argument("--" + arg, type=Path, required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    for arg in COUNTS:
        group.add_argument("--" + arg, type=Path)
    parser.add_argument("--platform", choices=["windows", "linux"], default="windows")
    parser.add_argument("--windows-reference", type=Path,
                        help="the same modules' Windows archive used by the original Lean stage")
    parser.add_argument("--llvm", type=Path, help="opt into batch mode with the trusted libLLVM-23.dll")
    parser.add_argument("--batch-size", type=int, help="modules per Clang batch, 1..64 (default 12)")
    parser.add_argument("--ready-only", action="store_true")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--reserve-mib", type=int, default=4096)
    objects(parser.parse_args())
