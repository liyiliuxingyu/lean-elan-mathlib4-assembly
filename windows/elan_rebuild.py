#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build or validate the offline Win64 Elan kit with a native x64 linker."""
import argparse
import json
import os
from pathlib import Path

from elan_images import file_in
from elan_kit import source_files
from elan_layout import HERE, LAYOUT, PROFILE, paths
from elan_startup import catalog, expected
from lean_rebuild import BOOT_PACKER, FIXED_PACKER, SOURCE_PACKER, build_driver, inventory_bytes, launch_bytes, pack, safe
from rebuild_sdk import digest, hash_path, require

NAME = "Elan-Rebuild"
IMAGES = "Elan-Windows-Images"
EXE = "ElanRebuild.exe"
LIST = "SHA256SUMS.txt"
SOURCES = "70a1c1d53af3e425327e8569dbcb2df997f1b0067880089f4225280025d2a027"
TOOLS = {"bin/lean-pack.exe": SOURCE_PACKER,
         "bin/lean-object.exe": "effbd729565cad910499c3a599f590e2a5734a17ed19b5e7d4ed64bd8cca1049",
         "bin/lean-assemble.exe": "413a7bdf0e4aec7e3eb0e99df568e41c9a59ed8a593a880477b3e2e175074640"}


def profile():
    meta = catalog()
    p = json.loads(PROFILE.read_bytes())
    require(p["schema"] == 1 and p["inputs"] == meta["link_inputs_sha256"] and
            p["executable"] == meta["executable"] and p["counts"]["inputs"] == len(paths()) == 177,
            "incompatible layout")
    return p


def products():
    return {**{"Inputs/" + k: h for k, h in sorted(expected(catalog()).items())},
            "elan.exe": profile()["executable"]}


def report():
    return ("Elan 4.2.4 / Windows x64 / SHA-256 MATCH\r\n" +
            "".join(h + "  " + k + "\r\n" for k, h in products().items())).encode("ascii")


def launchers():
    return {"Build-Elan.cmd": launch_bytes("Build-Elan-Native.cmd", "ascii"),
            "README.txt": launch_bytes("Elan-Native.txt", "utf-8-sig"),
            "LICENSES/LeanAsm/LICENSE": (HERE.parent / "LICENSE").read_bytes()}


def controls():
    return {**TOOLS, LAYOUT: profile()["layout"],
            **{k: digest(v) for k, v in launchers().items()}}


def validate(files):
    src = {k[len(IMAGES)+1:]: v for k, v in files.items() if k.startswith(IMAGES+"/")}
    require(len(src) == 1609 and sum(k.endswith(".s") for k in src) == 785 and
            digest(inventory_bytes(src)) == SOURCES, "unexpected assembly sources or licenses")
    fixed = {k: v for k, v in files.items() if not k.startswith(IMAGES+"/")}
    require(fixed == controls(), "unexpected tool, plan or guide")


BOOT_TOOLS = {
    "bin/lean-pack.exe": BOOT_PACKER,
    "bin/lean-object.exe": "5e7f58e15afd0ed1625b411ea403b4dd6585c82fc5b4d9fff29ef890ad259532",
    "bin/lean-assemble.exe": "e43dca3724048cd3d3b47ef2c3b76a1f07fad1bfd01f3b47556db31641ff9b8f",
}


REPACK_INPUTS = "127d2d40250f3a7a13f1be316c29a7ab9753ec4a8029f75e9251a05ca800127a"


def generate(files, *, bootstrap=False, fixed=False, repack=None):
    validate(files)
    if bootstrap:
        # Verify the archived distribution first. Only the three reviewed
        # tool hashes are changed for the new assembly-built driver.
        files = {**files, **BOOT_TOOLS}
    if fixed:
        require(bootstrap, "fixed profile requires the assembly bootstrap")
        files["bin/lean-pack.exe"] = FIXED_PACKER
    if repack is not None:
        from lean_rebuild import REPACK_PACKER
        require(bootstrap and not fixed and digest(inventory_bytes(repack)) == REPACK_INPUTS,
                "unexpected .reloc64 Elan inputs")
        files = {k: h for k, h in files.items() if not k.startswith(IMAGES + "/")}
        files.update({IMAGES + "/" + k: h for k, h in repack.items()})
        files["bin/lean-pack.exe"] = REPACK_PACKER
    return driver_tables(files)


def field_driver(images):
    """The layout and Expected files remain the original ones."""
    from lean_rebuild import FIELD_PACKER
    require(len(images) == 1612 and sum(k.endswith(".s") for k in images) == 785 and
            digest(inventory_bytes(images)) ==
            "021ec073fb08c7431d3a5c6e50041f3115bde61221cba3e84271cf5333a78893",
            "unexpected Elan field inputs")
    files = {**controls(), **BOOT_TOOLS}
    files["bin/lean-pack.exe"] = FIELD_PACKER
    files.update({IMAGES + "/" + k: h for k, h in images.items()})
    return driver_tables(files)


def driver_tables(files):
    products_by_name = products()
    rows = [("sources", dict(sorted(files.items()))),
            ("options", {"Inputs/ld.rsp": products_by_name["Inputs/ld.rsp"]}),
            ("programs", {"elan.exe": products_by_name["elan.exe"]}),
            ("link_inputs", {"Inputs/"+k: products_by_name["Inputs/"+k] for k in paths()}),
            ("link_plans", {LAYOUT: files[LAYOUT]})]
    labels, tables = ['.section .rdata,"dr"'], []
    for group, items in rows:
        tables.extend([".balign 8", group + ":"])
        for i, (key, h) in enumerate(items.items()):
            tag = group + str(i)
            path = ("..\\" if group == "link_plans" else "") + safe(key).replace("/", "\\")
            labels.append(tag + ": .asciz " + json.dumps(path))
            tables.extend([".quad " + tag, ".byte " + ",".join(map(str, bytes.fromhex(h)))])
            if group == "programs":
                tables.append(".quad link_plans")
        tables.append(".quad 0")
    text = report().decode("ascii")
    labels.append("report_all: .ascii " + json.dumps(text))
    labels.append(".set report_all_size, " + str(len(text)))
    return "\n".join(labels + tables) + "\n"


def create(dest, src, tools, layout):
    require(dest.name == NAME and not dest.exists() and
            all(not dest.is_relative_to(p) for p in (src, tools)),
            "use a new, separate Elan-Rebuild folder")
    require(os.name != "nt" or len(str(dest).encode("utf-16-le")) <= 256, "shorter path needed")
    dest.mkdir(parents=True)
    files = {}

    def put(key, data):
        target = dest / safe(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as f:
            f.write(data)
        files[key] = digest(data)

    for key in source_files(src):
        put(IMAGES + "/" + key, file_in(src, key).read_bytes())
    for key in TOOLS:
        put(key, file_in(tools, Path(key).name).read_bytes())
    put(LAYOUT, layout.read_bytes())
    for key, data in launchers().items():
        put(key, data)
    build_driver(dest, EXE, generate(files), native=True, elan=True)
    files[EXE] = hash_path(dest / EXE)
    put(LIST, inventory_bytes(files))
    print("Driver", files[EXE])


def hashes(folder):
    result = {}
    for file in folder.rglob("*"):
        require(not file.is_symlink() and file.resolve().is_relative_to(folder),
                "link outside folder")
        if file.is_file():
            result[safe(file.relative_to(folder).as_posix())] = hash_path(file)
    return result


def verify(dest):
    require(dest.name == NAME and dest.is_dir(), "expected " + NAME)
    files = hashes(dest)
    checksum = files.pop(LIST, None)
    require(checksum == digest(inventory_bytes(files)), "changed checksums")
    require(EXE in files, "missing driver")
    validate({k: h for k, h in files.items() if k != EXE})
    print("Verified", len(files), "files")
    return files


def verify_run(folder):
    require(hashes(folder) == {**products(), "MATCH.txt": digest(report())},
            "different output files or report")
    print("Verified 169 libraries, 8 standalone objects, ld.rsp, elan.exe and MATCH.txt")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--create", type=Path, help="new Elan-Rebuild directory")
    mode.add_argument("--verify", type=Path, help="pristine Elan-Rebuild directory")
    mode.add_argument("--run", type=Path, help="newly generated Run-* directory")
    p.add_argument("--source", type=Path, help=IMAGES)
    p.add_argument("--bin", type=Path, help="directory with portable x64 tools")
    p.add_argument("--layout", type=Path, help=LAYOUT)
    p.add_argument("--zip", type=Path, help="new ZIP file outside the kit")
    a = p.parse_args()
    paths_in = a.source, a.bin, a.layout
    if (a.create and not all(paths_in)) or (not a.create and any(paths_in)):
        p.error("--create requires --source, --bin and --layout together")
    if a.run:
        if a.zip:
            p.error("--zip requires --create or --verify")
        verify_run(a.run.resolve(strict=True))
        return
    dest = (a.create or a.verify).resolve()
    if a.create:
        create(dest, *(p.resolve(strict=True) for p in paths_in))
    files = verify(dest)
    if a.zip:
        pack(dest, a.zip.resolve(), files, root=NAME, checksum=LIST)


if __name__ == "__main__":
    main()
