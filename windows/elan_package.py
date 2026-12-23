#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit the relinked Elan, then publish a local proxy kit and separate assembly ZIP."""
import argparse
import json
from pathlib import Path
import re
import tempfile
import zipfile

from combined import text_file, transfer, validate_name
from elan_build import COMMIT, TREE
from elan_c import native_coff
from elan_native import ELAN_LIBS, TARGET, fuse_rex64
from rebuild_sdk import digest, hash_path, require, stable

HERE = Path(__file__).resolve().parent
FOLDER = "Elan-4.2.4"
ALIASES = ("elan", "lean", "lake")


def read_index(root, name):
    data = json.loads((root / name).read_bytes())
    for key, value in data["files"].items():
        validate_name(key)
        path = (root / key).resolve(strict=True)
        require(path.is_relative_to(root) and hash_path(path) == value, "modified input " + key)
    return data


def units(build, report):
    require(report["target"] == TARGET and report["executable"] == "elan-init.exe" and
            report["native_reassembled"] == report["native_members"] > 0 and report["std_inputs"],
            "expected the complete Elan export with native code")
    source = build / "assembly"
    table = report["units"]
    files, index, archives, references = {}, ["unit\tkind\tname\tassembly\tobject\tdisassembly\n"], set(), set()
    kinds = {}
    members, sizes, distinct = 0, [0, 0], set()
    for key, info in sorted(table.items()):
        require(re.fullmatch(r"[a-zA-Z0-9_][A-Za-z0-9_.-]*", key), "invalid unit")
        validate_name(key)
        kind = info["kind"]
        require(kind in ("native", "crate", "entry", "allocator"), "unknown unit")
        kinds.setdefault(kind, []).append(key)
        folder = source / key
        asm, obj, listing = ("assembly/" + key + "/" + name
                             for name in ("module.s", "module.o", "module.disasm.txt"))
        for part, field in ((asm, "assembly"), (obj, "object"), (listing, "listing")):
            path = (build / part).resolve(strict=True)
            require(path.is_relative_to(build) and hash_path(path) == info[field], "changed " + part)
            files[part] = path
        label = info.get("source", key)
        require(not re.search(r"[/\\:\t\n\r]", label), "invalid source label")
        data = files[obj].read_bytes()
        require(len(data) == info["object_bytes"] and files[asm].stat().st_size == info["assembly_bytes"] and
                digest(native_coff(data)) == info["normalized"], "different COFF member " + key)
        sizes[0] += info["assembly_bytes"]
        sizes[1] += len(data)
        if kind == "native":
            require(key == "c-" + info["normalized"], "wrong native key")
            distinct.add(info["normalized"])
        else:
            original = folder / ("emitted.s" if info["fused_rex64"] else "module.s")
            require(hash_path(original) == info["emitted"] and
                    fuse_rex64(original.read_bytes()) == (files[asm].read_bytes(), info["fused_rex64"]),
                    "changed assembly transformation " + key)
            if info["fused_rex64"]:
                files["assembly/" + key + "/emitted.s"] = original
        if kind == "crate":
            lib = "libraries/lib" + key + ".rlib"
            path = build / lib
            require(hash_path(path) == info["archive"], "changed library " + key)
            raw = path.read_bytes()
            pos = info["offset"]
            require(pos >= 0 and raw[pos:pos+len(data)] == data, "wrong Rust member " + key)
            archives.add(key.rpartition("-")[0])
            for member in info["native"]:
                stamp = member["normalized"]
                require(re.fullmatch("[a-f0-9]{64}", stamp), "bad member ID")
                references.add(stamp)
                start = member["offset"]
                code = (source / ("c-" + stamp) / "module.o").read_bytes()
                require(start >= 0 and raw[start:start+len(code)] == code, "wrong native member " + key)
                members += 1
            files[lib] = path
        index.append("\t".join((key, kind, label, asm, obj, listing)) + "\n")
    require(kinds.get("entry") == ["elan_init"] and kinds.get("allocator") == ["rust_allocator"]
            and ELAN_LIBS <= archives and report["reassembled"] == len(table) - len(distinct)
            and references == distinct and members == report["native_members"]
            and len(distinct) == report["distinct_native"]
            and sizes == [report["assembly_bytes"], report["object_bytes"]], "invalid totals")
    return files, "".join(index).encode()


def write_zip(dest, prefix, files):
    hashes = {}
    with zipfile.ZipFile(dest, "x", allowZip64=True) as z:
        for name, source in sorted(files.items()):
            validate_name(name)
            entry = zipfile.ZipInfo(prefix + name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            entry.compress_type = zipfile.ZIP_DEFLATED
            with source.open("rb") as src, z.open(entry, "w") as dst:
                hashes[entry.filename] = transfer(src, dst)
    with zipfile.ZipFile(dest) as z:
        require(len(set(k.casefold() for k in hashes)) == len(hashes) == len(z.namelist()), "ZIP names")
        for key, checksum in hashes.items():
            with z.open(key) as src:
                require(transfer(src) == checksum, "damaged ZIP member " + key)
    print(dest.name, len(hashes), "members", hash_path(dest), flush=True)


def package(args):
    build, notices, tests = (p.resolve(strict=True) for p in (args.build, args.notices, args.tests))
    out = args.out.resolve()
    require(not out.exists() and not any(out.is_relative_to(p) for p in (build, notices, tests)),
            "choose a new separate output")
    meta = read_index(notices, "NOTICES.json")
    require(meta["commit"] == COMMIT and meta["tree"] == TREE and len(meta["crates"]) == 268,
            "incorrect Elan notices")
    result = json.loads((build / "BUILD.json").read_bytes())
    program = build / "elan-init.exe"
    check = json.loads((tests / "TESTS.json").read_bytes())
    require(check["version"] == "4.2.4" and len(check["tests"]) >= 28 and
            hash_path(program) == result["exe_sha256"] == check["sha256"] and
            program.stat().st_size == result["bytes"], "wrong or untested executable")
    listing, index = units(build, result)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "result"
        app = stage / FOLDER
        target = {}

        def add(name, data):
            validate_name(name)
            dst = app / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            with dst.open("xb") as stream:
                stream.write(data)
            target[name] = dst

        for name in ALIASES:
            add("bin/" + name + ".exe", program.read_bytes())
        add("Elan-Test.cmd", text_file("Elan-Test.cmd"))
        add("README.txt", text_file("Elan-Guide.txt"))
        for key in ("Platform.lean", "Rejected.lean"):
            add("examples/" + key, (HERE.parent / "tests/export" / key).read_bytes())
        for key in ("BUILD.json", "IMPORTS.txt"):
            add("reports/" + key, (build / key).read_bytes())
        add("reports/TESTS.json", (tests / "TESTS.json").read_bytes())
        add("reports/UNITS.tsv", index)
        for key in [*meta["files"], "NOTICES.json"]:
            add("LICENSES/" + key, (notices / key).read_bytes())
        add("ELAN.json", stable(dict(schema=1, version=check["version"], target=TARGET, commit=COMMIT,
            tree=TREE, compiler=check["lean"], lake=check["lake"], executable=check["sha256"],
            files={name: hash_path(path) for name, path in sorted(target.items())})))
        read_index(app, "ELAN.json")
        write_zip(stage / "LeanAsm-Elan-4.2.4-Windows-x64.zip", FOLDER + "/", target)
        for name, path in target.items():
            if name.startswith(("LICENSES/", "reports/")):
                listing[name] = path
        write_zip(stage / "Elan-Windows-x64.zip", "", listing)
        stage.rename(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("build", "notices", "tests", "out"):
        parser.add_argument("--" + k, required=True, type=Path)
    package(parser.parse_args())
