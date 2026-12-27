#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Publish three Elan entry points from a verified native build and its offline tests."""
import argparse
import json
from pathlib import Path
import zipfile

from combined import ELAN, text_file, validate_name
from elan_build import COMMIT, TREE
from elan_native import TARGET
import elan_rebuild as native
import lean_rebuild as lean
from rebuild_sdk import digest, require, stable

HERE = Path(__file__).resolve().parent
CASES = """version help recursion empty empty-state missing-local bad-link default default-state
which-lean which-lake run default-proxy explicit-proxy environment lake-proxy link linked-list
nested-project override overrides override-which unset after-unset bad-project run-source
reject-proof final-state""".split()
REJECTIONS = {"recursion", "missing-local", "bad-link", "bad-project", "reject-proof"}


def expected_tests():
    products = lean.profile()["products"]
    return dict(version="4.2.4", sha256=native.profile()["executable"],
                lean=products["lean.exe"], lake=products["LakeMain.exe"],
                output_sha256=digest(b"42"),
                tests=[dict(test=k, exit=int(k in REJECTIONS)) for k in CASES])


def check_tests(report):
    require(stable(report) == stable(expected_tests()),
            "need the complete native Elan, Lean and Lake proxy test report")


def notice_path(key):
    if key == "LICENSES/LeanAsm/LICENSE":
        return key
    if key.startswith(native.IMAGES + "/"):
        name = key[len(native.IMAGES) + 1:]
        if name.startswith("LICENSES/"):
            return name
        if name in ("ALL-UNITS.tsv", "ELAN-SOURCES.json", "STARTUP.json"):
            return "reports/" + name


def inventory(files, tests):
    return stable(dict(schema=1, version=tests["version"], target=TARGET, commit=COMMIT, tree=TREE,
                       compiler=tests["lean"], lake=tests["lake"], executable=tests["sha256"],
                       layout=native.profile()["layout"], files=files))


def verify_proxies(entries, kit):
    """Bind all aliases and their test evidence to this assembly kit."""
    tests = expected_tests()
    existing = dict(entries)
    manifest = existing.pop("ELAN.json", None)
    require(all(existing.get("bin/" + n + ".exe") == tests["sha256"]
                for n in ("elan", "lean", "lake")), "different Elan proxies")
    require(existing.get("reports/TESTS.json") == digest(stable(tests)) and
            existing.get("reports/MATCH.txt") == digest(native.report()) and
            existing.get("reports/elan-layout.json") == digest(stable(native.profile())),
            "wrong native Elan reports")
    for name, h in kit.items():
        key = notice_path(name)
        if key:
            require(existing.get(key) == h, "different Elan notice or unit table " + key)
    require(digest(inventory(existing, tests)) == manifest, "inconsistent proxy manifest")


def sources(archive):
    """Copy only the reviewed notices and unit tables. Never extract or run the ZIP."""
    root = native.NAME + "/"
    with zipfile.ZipFile(archive) as z:
        names = [i.filename for i in z.infolist()]
        require(len(set(k.casefold() for k in names)) == len(names) and
                all(i.filename == i.orig_filename and i.filename.startswith(root)
                    for i in z.infolist()), "unexpected name in native build kit")
        listing = z.read(root + native.LIST)
        records = {}
        for line in listing.decode("ascii").splitlines():
            h, sep, k = line.partition("  ")
            require(sep and k not in records and k != native.LIST and len(h) == 64,
                    "bad Elan kit inventory")
            validate_name(k)
            records[k] = h
        require(native.EXE in records and native.inventory_bytes(records) == listing and
                set(names) == {root + n for n in (*records, native.LIST)}, "incomplete Elan kit")
        native.validate({k: h for k, h in records.items() if k != native.EXE})
        included = {}
        for key, h in records.items():
            data = z.read(root + key)
            require(digest(data) == h, "changed Elan kit file " + key)
            path = notice_path(key)
            if path:
                require(path not in included, "duplicate notice " + path)
                included[path] = data
    notices = json.loads(included["LICENSES/NOTICES.json"])
    require(notices["commit"] == COMMIT and notices["tree"] == TREE and
            len(notices["crates"]) == 268 and all(
                digest(included["LICENSES/" + name]) == value
                for name, value in notices["files"].items()), "wrong dependency notices")
    return included


def collect(kit, run, tests):
    native.verify_run(run)
    results = json.loads(tests.read_bytes())
    check_tests(results)
    program = (run / "elan.exe").read_bytes()
    require(digest(program) == results["sha256"], "unverified proxy program")
    report = (run / "MATCH.txt").read_bytes()
    require(report == native.report(), "changed native build report")
    payload = sources(kit)
    for name in ("elan", "lean", "lake"):
        payload["bin/" + name + ".exe"] = program
    payload["Elan-Test.cmd"] = text_file("Elan-Test.cmd")
    payload["README.txt"] = text_file("Elan-Guide.txt")
    for name in ("Platform.lean", "Rejected.lean"):
        payload["examples/" + name] = (HERE.parent / "tests/export" / name).read_bytes()
    payload["reports/MATCH.txt"] = report
    payload["reports/TESTS.json"] = stable(results)
    payload["reports/elan-layout.json"] = stable(native.profile())
    payload["ELAN.json"] = inventory({k: digest(data) for k, data in payload.items()}, results)
    return payload


def package(kit, run, tests, archive):
    output = archive.resolve()
    require(not output.exists() and not output.is_relative_to(run.resolve()),
            "use a new archive outside the build output")
    payload = collect(kit, run, tests)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for key, data in sorted(payload.items()):
            validate_name(key)
            info = zipfile.ZipInfo(ELAN + key)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(output) as z:
        require(len(z.infolist()) == len(payload) and
                all(z.read(ELAN + k) == data for k, data in payload.items()),
                "proxy ZIP verification failed")
    print("Verified", len(payload), "files including three native entry points")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, required=True, help="native Elan-Rebuild ZIP")
    parser.add_argument("--run", type=Path, required=True, help="verified Run-* folder")
    parser.add_argument("--tests", type=Path, required=True, help="elan_check.py TESTS.json")
    parser.add_argument("--archive", type=Path, required=True, help="new Elan-4.2.4 ZIP")
    args = parser.parse_args()
    package(args.kit, args.run, args.tests, args.archive)
