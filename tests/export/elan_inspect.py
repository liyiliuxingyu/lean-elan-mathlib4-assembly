#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit Elan assembly, COFF and disassembly, including results from both runtime modes."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "windows"))
from elan_bundle import inspect, SUMMARY
from elan_c import native_coff
from elan_emit import prng_recipe
from elan_imports import IMPORT, import_label
from elan_native import TARGET
from assembly_export import entry
from rebuild_sdk import digest, hash_path, require, stable


def audit(args, sources, dest):
    meta = inspect(sources)
    first = json.loads((args.both / "BUILD.json").read_bytes())
    second = json.loads((args.regenerated / "BUILD.json").read_bytes())
    require(args.sha256 == first["archive"] == second["archive"] and
            first["target"] == second["target"] == TARGET and
            first["reference"] == second["reference"] == meta["reference"], "different build inputs")
    require(first["objects"] == second["objects"] and first["imports"] == second["imports"]
            and first["prng"] == second["prng"], "different object results")
    rows = ["unit\tkind\tassembly_sha256\tobject_sha256\tlisting_sha256\n"]
    reference, current = first["programs"]["reference"], second["programs"]["regenerated"]
    require(first["programs"]["regenerated"] == current and
            reference["sha256"] == meta["reference"] and reference["identical"] and
            reference["rust_libraries"] == 20 and current["rust_libraries"] == 0 and
            reference["imported_dlls"] == current["imported_dlls"], "invalid link results")
    for folder, link, name in [(args.both, reference, "reference"), (args.both, current, "regenerated"),
                               (args.regenerated, current, "regenerated")]:
        path = folder / name
        require(hash_path(path / "elan.exe") == link["sha256"] and
                hash_path(path / "00-imports" / IMPORT) == first["imports"], "wrong executable or import archive")
        if name == "regenerated":
            require(hash_path(path / "libprng.a") == first["prng"], "wrong ProcessPrng library")
    ref, rebuilt = [json.loads(p.read_bytes()) for p in (args.reference_tests, args.regenerated_tests)]
    require(ref["sha256"] == reference["sha256"] and rebuilt["sha256"] == current["sha256"] and
            ref["version"] == rebuilt["version"] == "4.2.4" and
            all(ref[k] == rebuilt[k] for k in ("lean", "lake", "tests", "output_sha256")) and
            len(ref["tests"]) == 28, "different Elan test outcomes")
    labels = dict(meta["imports"]["labels"])
    labels.update(prng_recipe()[0])
    expected = {k[:-2] for k in meta["files"] if k.endswith(".s")}
    require(first["objects"].keys() == expected, "unexpected compiled object inventory")
    sizes = {"assembly": 0, "object": 0, "listing": 0}
    for key in sorted(expected):
        folder = args.regenerated / "objects" / key
        source, obj, listing = [(folder / ("module." + ext)).read_bytes() for ext in ("s", "o", "disasm.txt")]
        require(source == sources.read(key + ".s") and native_coff(obj) == obj and
                digest(obj) == first["objects"][key] == hash_path(args.both / "objects" / key / "module.o")
                and b"file format coff-x86-64" in listing, "changed assembly result " + key)
        group, name = key.split("/")
        kind = meta["project"][name]["kind"] if group == "src" else group
        if group == "imports":
            require(import_label(name+".o", obj) == labels[name+".o"], "changed imported symbol")
        for k, ext, data in (("assembly", "s", source), ("object", "o", obj),
                             ("listing", "disasm.txt", listing)):
            sizes[k] += len(data)
            entry(dest, "objects/" + key + "/module." + ext, data)
        rows.append("\t".join((key, kind, digest(source), digest(obj), digest(listing))) + "\n")
    for k in sorted(meta["files"]):
        if k.startswith("LICENSES/"):
            entry(dest, k, sources.read(k))
    table = "".join(rows).encode("utf-8")
    entry(dest, "UNITS.tsv", table)
    entry(dest, SUMMARY, sources.read(SUMMARY))
    entry(dest, "Reference-Tests.json", stable(ref))
    entry(dest, "Regenerated-Tests.json", stable(rebuilt))
    result = dict(schema=1, version=meta["version"], target=TARGET, archive=args.sha256, programs=first["programs"],
                  sizes=sizes, objects=len(expected), index=digest(table), imports=first["imports"], prng=first["prng"],
                  tests=len(ref["tests"]), output_sha256=ref["output_sha256"], reference_tests=digest(stable(ref)),
                  regenerated_tests=digest(stable(rebuilt)))
    entry(dest, "ELAN-ASSEMBLY.json", stable(result))
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("archive", "both", "regenerated", "reference-tests", "regenerated-tests", "out"):
        p.add_argument("--" + key, type=Path, required=True)
    p.add_argument("--sha256", required=True)
    args = p.parse_args()
    out = args.out.resolve()
    require(not out.exists() and hash_path(args.archive) == args.sha256, "use a new directory and trusted ZIP")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as scratch:
        root = Path(scratch) / "result"
        root.mkdir()
        path = root / "Elan-Windows-x64-Inspect.zip"
        with zipfile.ZipFile(args.archive) as z, zipfile.ZipFile(path, "x") as dest:
            result = audit(args, z, dest)
        with zipfile.ZipFile(path) as z:
            require(len(z.namelist()) == len(set(z.namelist())) and z.testzip() is None, "damaged output")
            for k in ("ELAN-ASSEMBLY.json", "UNITS.tsv", "Reference-Tests.json", "Regenerated-Tests.json"):
                (root / k).write_bytes(z.read(k))
        root.rename(out)
    print("Verified", result["objects"], "units and", result["tests"], "tests per mode", hash_path(out / path.name))


if __name__ == "__main__":
    main()
