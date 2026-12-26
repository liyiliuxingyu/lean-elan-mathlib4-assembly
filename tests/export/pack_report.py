#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit a newly packed library and relinked programs against the fixed portable baseline."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile

from recovery_report import canonical, hash_path, require, verify
from assembly_only import catalog, checked_source
from check_exports import audit_exports


def audit(args, reports=Path(__file__).resolve().parent):
    platform = args.platform
    previous = reports / ("ASSEMBLED-" + platform.upper() + ".json")
    ref = json.loads(previous.read_bytes())
    reference = ref["result"]
    baseline = json.loads((reports / "ASSEMBLY-RESULTS.json").read_bytes())
    programs = baseline["results"][platform.capitalize()]["identical_executables"]
    require(hash_path(args.archive) == reference["archive_sha256"], "wrong source archive")
    with ZipFile(args.archive) as z:
        meta, rows, spec = catalog(z)
        require(meta["platform"] == platform and meta["target"] == reference["target"]
                and meta["modules_sha256"] == ref["receipt"]["modules_sha256"],
                "wrong platform or module table")
        size = sum(len(checked_source(z, spec, row)) for row in rows)
    require(size == reference["totals"]["assembly_bytes"] and len(rows) == reference["totals"]["objects"],
            "wrong assembly totals")
    native = args.native.resolve(strict=True)
    require(verify(native, platform) == (meta, rows), "different outputs or module order")
    library = native / "libLeanAsm.a"
    expected = {**spec["licenses"], **meta["programs"], "NATIVE.json": spec["native"],
                "MODULES.tsv": meta["modules_sha256"], "libLeanAsm.a": meta["archive_sha256"]}
    outputs = {}
    for item in native.rglob("*"):
        require(not item.is_symlink() and item.resolve().is_relative_to(native), "unexpected link")
        if item.is_file():
            outputs[item.relative_to(native).as_posix()] = hash_path(item)
    require(outputs == expected, "incomplete or different native tree")
    with library.open("rb") as stream:
        index = audit_exports(stream, platform)
    total = index["member_bytes"] + sum((native / key).stat().st_size for key in meta["programs"])
    require(index["members"] == reference["libLeanAsm"]["members"]
            and meta["archive_sha256"] == reference["libLeanAsm"]["sha256"]
            and total == reference["totals"]["object_bytes"], "different native library or size")
    actual = {}
    for folder in args.linked.iterdir():
        require(folder.is_dir(), "unexpected link output")
        found = [f for f in folder.iterdir() if f.name in programs and f.is_file()]
        require(len(found) == 1, "missing or ambiguous program in " + folder.name)
        image, = found
        info = programs[image.name]
        link = json.loads((folder / "LINK.json").read_bytes())
        digest = hash_path(image)
        require(image.name not in actual and image.stat().st_size == info["bytes"]
                and digest == info["sha256"] == link["files"][image.name]
                and info["linked"] == link["linked"] and info["required"] == link["required"],
                "wrong image or link receipt: " + image.name)
        actual[image.name] = digest
    require(actual == reference["identical_programs"] and actual.keys() == programs.keys(),
            "different or incomplete program set")
    return dict(schema=1, platform=platform, reference_sha256=hash_path(previous),
                packer_bytes=args.exe.stat().st_size, packer_sha256=hash_path(args.exe),
                source_sha256=reference["archive_sha256"], assembly_bytes=size, modules=len(rows),
                object_bytes=total, archive_bytes=library.stat().st_size, index=index,
                files=outputs, identical_programs=actual)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--platform", choices=("windows", "linux"), required=True)
    for key in ("archive", "exe", "native", "linked", "out"):
        p.add_argument("--" + key, type=Path, required=True)
    args = p.parse_args()
    result = audit(args)
    with args.out.open("xb") as f:
        f.write(canonical(result))
    print(result["platform"], result["index"]["exports"], "exports verified,",
          len(result["identical_programs"]), "matching executables")


if __name__ == "__main__":
    main()
