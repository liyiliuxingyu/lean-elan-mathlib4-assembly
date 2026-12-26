#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the two recovered assembly ZIPs, the restored libraries and all linked images."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from assembly_export import canonical, digest, require
from assembly_only import catalog, checked_source
from native_archive import hash_path
from verify_native import verify


def audit_source(data, target):
    # Generated instruction lines begin with a tab. Directives also begin with
    # a tab and dot. A .nops directive corresponds to one decoded NOP.
    instructions = data.count(b"\n\t") - data.count(b"\n\t.") + data.count(b"\n\t.nops ")
    require(b"\t.incbin" not in data and b"\t.include" not in data,
            "recovered assembly must be self-contained")
    prefix = b".text$" if target == "Windows" else b".text."
    count = 0
    for section in data.split(b"\n\t.section ")[1:]:
        if section.startswith(prefix):
            count += 1
            require(all(b"\n\t." + kind not in section for kind in
                        (b"byte ", b"zero ", b"ascii", b"quad ", b"long ")),
                    "literal code in recovered text")
    return Counter(objects=1, assembly_bytes=len(data), functions=count, instructions=instructions)


def audit_zip(archive, target, builder_sha256=None):
    total = Counter()
    with zipfile.ZipFile(archive) as z:
        meta, rows, spec = catalog(z)
        reco = spec["recovery"]
        require(meta["platform"] == target.lower() and reco["input"] == "native-objects"
                and reco["schema"] == 1, "unexpected recovery method or target")
        sample = {}
        for row in rows:
            code = checked_source(z, spec, row)
            total.update(audit_source(code, target))
            if row[0] == "Mathlib.Data.UInt":
                sample = dict(module=row[0], object_sha256=row[5], assembly_sha256=digest(code))
        require(sample and total["objects"] == 12120, "incomplete recovered tree")
        if builder_sha256 is None:
            for key, value in total.items():
                require(reco["totals"][key] == value, f"{target} {key} census differs: {value}")
        else:
            require(target in ("Windows", "Linux") and reco["builder_sha256"] == builder_sha256,
                    "unexpected native recovery program")
            for key in ("objects", "assembly_bytes"):
                require(reco[key] == total[key], f"{key} differs from recovery manifest")
            reco["totals"] = dict(total)
        print(target, dict(total), flush=True)
    return meta, rows, reco, sample


def audit(folder, target, ref, builder_sha256=None, archive=None):
    archive = archive or folder / ("LeanAsm-" + target + "-x64-FromObjects.zip")
    meta, rows, reco, sample = audit_zip(archive, target, builder_sha256)
    native = folder / "Native"
    require(verify(native, target.lower()) == (meta, rows), "different library or metadata")
    require(ref["target"] == meta["target"] and ref["module_objects"] == len(rows)
            and ref["drivers"] == meta["programs"] and ref["libLeanAsm"] ==
            dict(members=meta["members"], sha256=meta["archive_sha256"]), "native digest differs")
    sizes = sum((native / name).stat().st_size for name in meta["programs"])
    with (native / "libLeanAsm.a").open("rb") as f:
        f.seek(8)
        while h := f.read(60):
            size = int(h[48:58])
            if not h.startswith(b"/"):
                sizes += size
            f.seek(size + size % 2, 1)
    if builder_sha256 is not None:
        reco["totals"]["object_bytes"] = sizes
    require(sizes == reco["totals"]["object_bytes"], "native bytes differ")
    for ext, key in (("s", "assembly_sha256"), ("o", "object_sha256")):
        require(hash_path(folder / "one" / ("code."+ext)) == sample[key], "different UInt sample")
    actual = {}
    linked = folder / "Linked"
    expected = ref["identical_executables"]
    for root in sorted(linked.iterdir()):
        images = [f for f in root.iterdir() if f.is_file() and f.name in expected]
        require(len(images) == 1, "missing executable: " + root.name)
        image = images[0]
        key = image.name
        info = expected[key]
        require(key not in actual and image.stat().st_size == info["bytes"],
                "duplicate or wrong executable: " + key)
        sha = hash_path(image)
        summary = json.loads((root / "LINK.json").read_bytes())
        require(sha == info["sha256"] == summary["files"][image.name]
                and summary["linked"] == info["linked"] and summary["required"] == info["required"],
                "relinked image changed: " + key)
        actual[image.name] = sha
    require(actual.keys() == expected.keys(), "unexpected link targets")
    print(target, len(actual), "relinked files identical")
    method = (dict(llvm=reco["llvm"]) if builder_sha256 is None
              else dict(builder_sha256=builder_sha256))
    return dict(archive_sha256=hash_path(archive), archive_bytes=archive.stat().st_size,
                target=meta["target"], **method, totals=reco["totals"], sample=sample,
                libLeanAsm=ref["libLeanAsm"], identical_programs=actual)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("windows", "linux", "out"):
        p.add_argument("--" + key, type=Path, required=True)
    args = p.parse_args()
    previous = Path(__file__).with_name("ASSEMBLY-RESULTS.json")
    references = json.loads(previous.read_bytes())["results"]
    results = {t: audit(getattr(args, t.lower()), t, references[t]) for t in ("Windows", "Linux")}
    report = dict(schema=1, reference_sha256=hash_path(previous), results=results,
                  inputs="Native libraries, five separate driver objects, module table and notices",
                  check="Identical normalized AMD64 COFF and exact ELF64, static libraries and linked images")
    with args.out.open("xb") as f:
        f.write(canonical(report))


if __name__ == "__main__":
    main()
