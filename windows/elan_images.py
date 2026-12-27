#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Export fixed-layout COFF sources, then rebuild Windows Elan from those sources alone."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

from elan_bundle import SUMMARY, catalog, runner
import elan_emit
import elan_imports
from elan_sources import link
from assembly_only import ordered
from rebuild_sdk import digest, hash_path, require, stable
from runtime_images import stats

REFERENCE = Path(__file__).resolve().parents[1] / "tests/export/ELAN-ASSEMBLY.json"
RECIPE = "3c4652d982dba9cade7f998f6c4fea87515a3a3755593b94fbda801cb14c7077"
INDEX = "REFERENCE.tsv"
REPORT = "IMAGES.json"


def read_inputs(recipe, index):
    ref = json.loads(REFERENCE.read_bytes())
    require(digest(recipe) == RECIPE and digest(index) == ref["index"], "wrong recipe or unit index")
    meta = json.loads(recipe)
    names = {n[:-2] for n in catalog(meta)}
    items = {}
    for row in index.decode("utf-8").splitlines()[1:]:
        name, kind, assembly, obj, listing = row.split("\t")
        require(name in names and name not in items, "unexpected or duplicate unit")
        items[name] = obj
    require(set(items) == names and len(items) == ref["objects"], "different object set")
    return meta, ref, items


def file_in(folder, name):
    path = (folder / name).resolve(strict=True)
    require(path.is_relative_to(folder) and path.is_file(), "invalid file: " + name)
    return path


def invoke(exe, *args):
    # Do not offer the compiler, assembler or archiver on the search path.
    env = {"PATH": "/nonexistent"}
    if os.name == "nt":
        root = os.environ["SystemRoot"]
        env.update(SystemRoot=root, WINDIR=root, PATH=str(Path(root) / "System32"))
    subprocess.run([exe, *args], check=True, timeout=120, env=env,
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)


def export(args, source, dest, scratch):
    with zipfile.ZipFile(source) as z:
        names = z.namelist()
        require(len(names) == len(set(names)), "duplicate input member")
        recipe = z.read(SUMMARY)
        index = z.read("UNITS.tsv")
        meta, ref, items = read_inputs(recipe, index)
        (dest / SUMMARY).write_bytes(recipe)
        (dest / INDEX).write_bytes(index)
        for name, expected in meta["files"].items():
            if name.startswith("LICENSES/"):
                data = z.read(name)
                require(digest(data) == expected, "changed license")
                dst = dest / name
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(data)
        images = dest / "Images"
        images.mkdir()

        def generate(pair):
            i, key = pair
            folder = scratch / str(i)
            folder.mkdir()
            obj = folder / "unit.o"
            raw = z.read("objects/" + key + "/module.o")
            require(digest(raw) == items[key], "wrong input: " + key)
            obj.write_bytes(raw)
            src = images / f"e{i:03}.s"
            invoke(args.reader, "--image", obj, src)
            require(obj.read_bytes() == raw, "input was modified")
            obj.unlink()
            invoke(args.assembler, src, obj)
            require(obj.read_bytes() == raw, "image mismatch: " + key)
            data = src.read_bytes()
            return dict(name=key, source=src.name, sha256=digest(data), object=items[key],
                        source_bytes=len(data), object_bytes=len(raw), **stats(data, "windows"))

        rows = []
        totals = Counter()
        lines = ["unit\tsource\tinstructions\tcode_relocations\tobject_sha256\n"]
        for row in ordered(list(enumerate(sorted(items))), args.jobs, generate):
            rows.append(row)
            totals.update({k: v for k, v in row.items() if type(v) is int})
            lines.append("{name}\tImages/{source}\t{instructions}\t{code_relocations}\t{object}\n".format(**row))
        require(totals["object_bytes"] == ref["sizes"]["object"], "object size mismatch")
        print("Matched", len(rows), "objects", dict(totals), flush=True)
        (dest / "UNITS.tsv").write_bytes("".join(lines).encode("utf-8"))
        (dest / REPORT).write_bytes(stable(dict(schema=1, target=meta["target"], units=rows, totals=totals)))


def checked_sources(source):
    recipe = file_in(source, SUMMARY).read_bytes()
    index = file_in(source, INDEX).read_bytes()
    meta, ref, items = read_inputs(recipe, index)
    for name, expected in meta["files"].items():
        if name.startswith("LICENSES/"):
            require(hash_path(file_in(source, name)) == expected, "changed license")
    report = json.loads(file_in(source, REPORT).read_bytes())
    rows = report["units"]
    require(report["schema"] == 1 and report["target"] == meta["target"]
            and len(rows) == len(items), "wrong image set")
    for i, name in enumerate(sorted(items)):
        row = rows[i]
        key = f"e{i:03}.s"
        require(row["name"] == name and row["object"] == items[name] and row["source"] == key,
                "wrong unit: " + name)
        require(hash_path(file_in(source, "Images/" + key)) == row["sha256"], "changed source: " + name)
    return meta, ref, rows


def import_archives(meta, ref, objects):
    def make(names, symbols, expected):
        parts = [objects["imports/" + name[:-2] + ".s"].read_bytes() for name in names]
        data = elan_imports.archive(parts, symbols, names)
        require(digest(data) == expected, "import archive mismatch")
        return data

    info = meta["imports"]
    labels, symbols = elan_emit.prng_recipe()
    return (make(info["members"], info["symbols"], ref["imports"]),
            make([name for name, _ in labels], symbols, ref["prng"]))


def restore(args, source, dest):
    meta, ref, rows = checked_sources(source)
    root = dest / "objects"
    root.mkdir()

    def assemble(row):
        name = row["name"]
        src = file_in(source, "Images/" + row["source"])
        out = root / name / "module.o"
        out.parent.mkdir(parents=True)
        invoke(args.assembler, src, out)
        require(hash_path(out) == row["object"], "different reconstructed object: " + name)
        return name + ".s", out

    objects = dict(ordered(rows, args.jobs, assemble))
    require(len(objects) == ref["objects"], "incomplete assembly")
    imports = import_archives(meta, ref, objects)
    print("Verified", len(objects), "new objects and both import archives", flush=True)
    for name, expected in meta["files"].items():
        if name.startswith("LICENSES/"):
            data = file_in(source, name).read_bytes()
            require(digest(data) == expected, "changed license")
            dst = dest / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
    if args.command == "objects":
        (dest / elan_imports.IMPORT).write_bytes(imports[0])
        (dest / "libprng.a").write_bytes(imports[1])
    if args.command == "restore":
        llvm, mingw = args.llvm.resolve(strict=True), args.mingw.resolve(strict=True)
        ctx = llvm, mingw, runner([mingw, llvm], args.reserve_mib), args.jobs, None
        expected = ref["programs"]["regenerated"]
        info = link(ctx, dest / "regenerated", meta, objects, imports, None, expected["sha256"])
        require(info == expected, "different linked program or DLL set")
        (dest / "RESULT.json").write_bytes(stable(info))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    actions = p.add_subparsers(dest="command", required=True)
    generate = actions.add_parser("export", help="read Elan-Windows-x64-Inspect.zip")
    objects = actions.add_parser("objects", help="reassemble all 609 objects without linking")
    build = actions.add_parser("restore", help="reassemble and link the pinned regenerated EXE")
    for parser in (generate, objects, build):
        parser.add_argument("source", type=Path)
        parser.add_argument("--out", required=True, type=Path)
        parser.add_argument("--assembler", required=True, type=Path)
        parser.add_argument("--jobs", type=int, default=2)
    generate.add_argument("--reader", required=True, type=Path)
    build.add_argument("--llvm", required=True, type=Path)
    build.add_argument("--mingw", required=True, type=Path)
    build.add_argument("--reserve-mib", type=int, default=4096)
    args = p.parse_args()
    require(1 <= args.jobs <= 16, "use 1 to 16 jobs")
    args.assembler = args.assembler.resolve(strict=True)
    if args.command == "export":
        args.reader = args.reader.resolve(strict=True)
    source = args.source.resolve(strict=True)
    target = args.out.resolve()
    require(not target.exists() and not target.is_relative_to(source), "choose a new separate output")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        dest = Path(tmp) / "result"
        dest.mkdir()
        if args.command == "export":
            export(args, source, dest, Path(tmp))
            checked_sources(dest)
        else:
            restore(args, source, dest)
        dest.rename(target)


if __name__ == "__main__":
    main()
