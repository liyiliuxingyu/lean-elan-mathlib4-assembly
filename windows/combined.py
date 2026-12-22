#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build and verify a relocatable, four-part LeanAsm Windows ZIP64 archive."""
import argparse
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tempfile
import zipfile

from replay import inventory, require, sha

HERE = Path(__file__).resolve().parent
FOLDER = "LeanAsm/"
LIST = "SHA256SUMS.txt"
OFFLINE = "Lean-4.39/"
BUILDER = "Lean-Builder/"
PORTABLE = "LeanAsm-Windows-x64/"
KERNEL = "Kernel-Replay/"
ESSENTIAL = {"README.txt", "Test-All.cmd", OFFLINE + "OFFLINE.json",
             OFFLINE + "bin/lean.exe", OFFLINE + "Offline-Test.cmd", BUILDER + "LeanAsmBuild.exe",
             BUILDER + "Build-File.cmd", BUILDER + "Builder-Test.cmd", PORTABLE + "Win7-Test.cmd",
             PORTABLE + "WinCheck.exe", PORTABLE + "LeanAsm.exe", KERNEL + "ReplayModules.exe",
             KERNEL + "Replay-Test.cmd", KERNEL + "MODULES.tsv", KERNEL + "replay.py"}


def validate_name(name):
    parts = name.split("/")
    require(all(p and p not in (".", "..") and not p.endswith((" ", ".")) and
                not re.search(r'[\x00-\x1f\\:*?"<>|]', p) and
                not re.fullmatch(r"(CON|AUX|NUL|PRN|COM[1-9]|LPT[1-9])(\..*)?", p, re.I)
                for p in parts), "invalid Windows member " + repr(name))


def transfer(src, dst=None):
    h = hashlib.sha256()
    for chunk in iter(lambda: src.read(1 << 20), b""):
        h.update(chunk)
        if dst is not None:
            dst.write(chunk)
    return h.hexdigest()


def text_file(source):
    text = (HERE / source).read_text(encoding="utf-8-sig").replace("\n", "\r\n")
    return text.encode("ascii" if source.endswith(".cmd") else "utf-8-sig")


def addon(driver, modules, dest):
    """Take only linked files that are explicitly recorded, never local logs."""
    source = driver.resolve(strict=True)
    link = json.loads((source / "LINK.json").read_bytes())
    require(link["executable"] == "ReplayModules.exe" and link["platform"] == "windows"
            and link["linked"] >= link["required"] > 0, "invalid replay link")
    files = link["files"]
    require({"ReplayModules.exe", "ReplayModules.lean", "ReplayModules.s", "ReplayModules.c",
             "ReplayModules.o", "replay_budget.s", "replay_budget.o"} <= files.keys(),
            "incomplete replay build")
    inventory(modules)
    dest.mkdir(parents=True)
    for name, signature in files.items():
        validate_name(name)
        require("/" not in name and sha(source / name) == signature, "linked file changed: " + name)
        with (source / name).open("rb") as src, (dest / name).open("xb") as dst:
            require(transfer(src, dst) == signature, "copy mismatch: " + name)
    (dest / "LINK.json").write_bytes((source / "LINK.json").read_bytes())
    (dest / "MODULES.tsv").write_bytes(modules.read_bytes())
    (dest / "replay.py").write_bytes((HERE / "replay.py").read_bytes())
    (dest / "Replay-Test.cmd").write_bytes(text_file("Replay-Test.cmd"))
    (dest / "README.txt").write_bytes(text_file("Replay-Guide.txt"))
    return link


class Archive:
    def __init__(self, target):
        self.target = target
        self.sums = {}
        self.seen = set()

    def add(self, name, src, expected=None):
        validate_name(name)
        require(name.casefold() not in self.seen, "Windows name collision " + name)
        self.seen.add(name.casefold())
        item = zipfile.ZipInfo(FOLDER + name)
        item.create_system = 3
        item.external_attr = 0o100644 << 16
        item.compress_type = zipfile.ZIP_DEFLATED
        # All individual files in the snapshot are below 2 GiB. The central
        # directory uses ZIP64 because there are more than 65535 members.
        with self.target.open(item, "w") as dst:
            checksum = transfer(src, dst)
        if expected is not None:
            require(checksum == expected, "file differs from manifest: " + name)
        self.sums[name] = checksum
        if len(self.sums) % 5000 == 0:
            print("Packed", len(self.sums), flush=True)

    def loaded(self, path, prefix, folder, index=None):
        if path.is_dir():
            require(index, "the portable component must be a ZIP")
            path = path.resolve(strict=True)
            metadata = (path / index).read_bytes()
            files = json.loads(metadata)["files"]
            for name, checksum in sorted(files.items()):
                validate_name(name)
                source = (path / name).resolve(strict=True)
                require(source.is_relative_to(path), "external file in component")
                with source.open("rb") as stream:
                    self.add(folder + name, stream, checksum)
            self.add(folder + index, io.BytesIO(metadata))
            return files
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            require(len(names) == len(set(names)) and all(n.startswith(prefix) for n in names),
                    "unexpected contents in " + path.name)
            files = {}
            if index:
                meta = json.loads(z.read(prefix + index))
                files = meta["files"]
                require(set(names) == {prefix + p for p in (*files, index)}, "manifest mismatch")
            for entry in sorted(names):
                name = entry[len(prefix):]
                with z.open(entry) as src:
                    self.add(folder + name, src, files.get(name))
        return files

    def finish(self):
        require(ESSENTIAL <= self.sums.keys(), "missing entries " + str(ESSENTIAL - self.sums.keys()))
        body = "".join(f"{h}  {n}\n" for n, h in sorted(self.sums.items()))
        self.add(LIST, io.BytesIO(body.encode()))


def metadata(path, prefix, name):
    if path.is_dir():
        return json.loads((path / name).read_bytes())
    with zipfile.ZipFile(path) as z:
        return json.loads(z.read(prefix + name))


def package(args, target, replay):
    with zipfile.ZipFile(target, "x", allowZip64=True, compression=zipfile.ZIP_DEFLATED) as archive:
        build = Archive(archive)
        build.add("README.txt", io.BytesIO(text_file("Complete-Guide.txt")))
        build.add("Test-All.cmd", io.BytesIO(text_file("Test-All.cmd")))
        kit = build.loaded(args.kit, "", OFFLINE, "OFFLINE.json")
        tools = build.loaded(args.builder, BUILDER, BUILDER, "BUILDER.json")
        build.loaded(args.portable, PORTABLE, PORTABLE)
        link = json.loads((replay / "LINK.json").read_bytes())
        native = metadata(args.kit, "", "reports/NATIVE.json")
        config = metadata(args.builder, BUILDER, "BUILDER.json")
        shell = metadata(args.kit, "", "reports/shell.json")
        resource = shell["files"].get("utf8.o")
        require(resource and resource == link["files"].get("utf8.o") == tools.get("lib/utf8.o"),
                "rebuild the modern components with the same --utf8 resource")
        require(link["archive_sha256"] == native["archive_sha256"] and
                link["cpp_build_sha256"] == kit["reports/RUNTIME.json"] and
                config["compiler"] == kit["bin/lean.exe"] and tools, "mixed builds")
        for path in sorted(replay.iterdir()):
            with path.open("rb") as stream:
                build.add(KERNEL + path.name, stream)
        build.finish()
        return build.sums


def manifest(z):
    entries = z.infolist()
    seen = set()
    for info in entries:
        path = info.filename
        require(path == info.orig_filename and path.startswith(FOLDER)
                and path.casefold() not in seen, "unexpected or repeated path: " + path)
        validate_name(path[len(FOLDER):])
        seen.add(path.casefold())
    body = z.read(FOLDER + LIST)
    files = {}
    for line in body.decode().splitlines():
        h, sep, name = line.partition("  ")
        require(sep and name != LIST and name not in files and re.fullmatch("[0-9a-f]{64}", h),
                "bad checksum row")
        files[name] = h
    files[LIST] = hashlib.sha256(body).hexdigest()
    require({FOLDER + name for name in files} == set(z.namelist()) and ESSENTIAL <= files.keys(),
            "incomplete package")
    return files


def check(path, expected=None, extract=None):
    with zipfile.ZipFile(path) as z:
        files = manifest(z)
        require(expected is None or files == expected, "archive and inputs differ")
        total = 0
        if extract:
            extract = extract.resolve()
            extract.mkdir(parents=True)
        for i, info in enumerate(z.infolist(), 1):
            name = info.filename[len(FOLDER):]
            if extract:
                out = extract / info.filename
                require(out.resolve().is_relative_to(extract), "output escape")
                out.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, (out.open("xb") if extract else contextlib.nullcontext()) as dst:
                require(transfer(src, dst) == files[name], "bad content " + name)
            total += info.file_size
            if i % 10000 == 0:
                print("Checked", i, flush=True)
    signature = sha(path)
    print("Verified", len(files), "files,", total, "bytes uncompressed, ZIP", path.stat().st_size,
          signature, flush=True)
    return signature


def build(args):
    archive = args.archive.resolve()
    require(archive.suffix.lower() == ".zip" and not archive.exists(), "choose a new ZIP")
    if args.addon:
        require(not args.addon.exists(), "choose a new directory for --addon")
    if args.extract:
        require(not args.extract.exists(), "choose a new directory for --extract")
    for path in (args.kit, args.builder, args.replay):
        if path.is_dir():
            require(not archive.is_relative_to(path.resolve()), "keep ZIP separate from inputs")
    archive.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=archive.parent) as scratch:
        folder = Path(scratch) / "Kernel-Replay"
        addon(args.replay, args.modules, folder)
        dest = Path(scratch) / archive.name
        expected = package(args, dest, folder)
        value = check(dest, expected, args.extract)
        if args.addon:
            folder.rename(args.addon)
        os.link(dest, archive)
    return value


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--check", action="store_true", help="check an existing archive only")
    parser.add_argument("--extract", type=Path, help="also unpack to a fresh directory")
    parser.add_argument("--addon", type=Path, help="keep the replay subdirectory beside the base kit")
    inputs = ("kit", "builder", "portable", "replay", "modules")
    for key in inputs:
        parser.add_argument("--" + key, type=Path)
    options = parser.parse_args()
    if options.check:
        check(options.archive, extract=options.extract)
    elif all(getattr(options, key) for key in inputs):
        build(options)
    else:
        parser.error("building needs --kit, --builder, --portable, --replay and --modules")
