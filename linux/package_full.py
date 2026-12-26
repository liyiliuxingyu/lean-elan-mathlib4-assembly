#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Prepare an offline Lean + Mathlib prefix for Alpine Linux x86-64."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import re
import sys
import tarfile
import tempfile
import zipfile

from runtime_link import (HERE, TARGET, check_runtime, digest, hash_path, require, verify,
                          verify_inputs, canonical, EVERYTHING_C)

sys.path.insert(0, str(HERE.parent / "tests/export"))
from windows_native import NUMBERS, expected

PREFIX = "LeanAsm-Linux-4.39"
PROGRAMS = {"shell": "lean", "lake": "lake", "ir": "leanir", "checker": "leanchecker",
            "export": "leanexport", "leanc": "leanc", "everything": "everything"}
EXAMPLES = ["Platform.lean", "Bootstrap.lean", "Identity.lean", "Rejected.lean", "Probe.lean",
            "Everything.lean", "Solver.lean", "linux_sdk.sh", "linux_smoke.sh", "linux_mathlib.sh"]
EXTENSIONS = (".olean", ".ilean", ".olean.private", ".olean.server", ".ir", ".ir.sig")
LIST = "SHA256SUMS.txt"
COPYRIGHT = "f9bc4423732350eb0b3f7ed7e91d530298476f8fec0c6c427a1c04ade22655af"


def safe(key):
    require(key and not re.search(r'[\x00-\x1f\\:*?"<>|]', key)
            and not {"", ".", ".."}.intersection(key.split("/")), "invalid kit path: " + key)
    return key


def mode(key):
    return 0o755 if key.startswith("bin/") or key == "Test-All.sh" else 0o644


def checksums(files):
    return "".join(h + "  " + k + "\n" for k, h in sorted(files.items())).encode()


def modules(rows, source):
    # Only data files for the exact module set are copied. Nothing from bin/
    # or an installed C toolchain is included.
    meta = json.loads((source / "OFFLINE.json").read_bytes())
    trusted = {k: v for k, v in meta["files"].items() if k.startswith("lib/lean/")}
    require(meta["modules"] == len(rows) == 12120, "wrong offline module count")
    for row in rows:
        key = "lib/lean/" + row[0].replace(".", "/")
        require(key + ".olean" in trusted and key + ".ilean" in trusted, "missing module: " + key)
        for ext in EXTENSIONS:
            if key + ext in trusted:
                src = source / safe(key + ext)
                require(src.resolve(strict=True).is_relative_to(source), "external module")
                yield key + ext, src, trusted.pop(key + ext)
    require(not trusted, "unexpected compiler artifacts")


def validate(files):
    require({k for k in files if k.startswith("bin/")} == {"bin/" + p for p in PROGRAMS.values()},
            "wrong programs")
    require({"Test-All.sh", "README.txt", "OFFLINE.json", "reports/RUNTIME.json", "reports/NATIVE.json",
             "include/lean/lean.h", "examples/Everything.c", "examples/numeric.txt", "examples/values.txt",
             "LICENSES/musl/COPYRIGHT", *("examples/" + p for p in EXAMPLES)} <= files.keys(),
            "missing Linux kit files")
    require(files["LICENSES/musl/COPYRIGHT"] == COPYRIGHT and
            files["examples/Everything.c"] == EVERYTHING_C, "incorrect reference inputs")
    counts = Counter(k[k.index("."):] for k in files if k.startswith("lib/lean/"))
    require(counts == {k: (12120 if k in (".olean", ".ilean") else 12117) for k in EXTENSIONS},
            "different module metadata counts")
    require(not any(k.lower().endswith((".exe", ".dll", ".so", ".apk"))
                    or re.search(r"\.so\.\d", k) for k in files), "unexpected host or distro binaries")


def resources(path, spec, meta):
    """Only the headers and expected C text for self-tests; never take binaries from this ZIP."""
    if not path:
        return {}
    with zipfile.ZipFile(path) as z:
        keys = ["sources/sdk/lean/" + name for name in meta["headers"]]
        keys.extend(("example/Everything.c", "example/LINK.json", "RUNTIME.json"))
        names = z.namelist()
        require(len(names) == len(set(names)) and all(key in names for key in keys),
                "missing or duplicate test resources")
        require(json.loads(z.read("RUNTIME.json")) == spec, "different reference runtime")
        link = json.loads(z.read("example/LINK.json"))
        require(link["archive_sha256"] == meta["archive_sha256"] and
                link["files"]["Everything.c"] == EVERYTHING_C, "wrong program reference")
        code = z.read("example/Everything.c")
        require(digest(code) == EVERYTHING_C, "changed C reference")
        files = {"Everything.c": code}
        for name, expected in meta["headers"].items():
            data = z.read("sources/sdk/lean/" + name)
            require(digest(data) == expected, "changed header " + name)
            files[name] = data
        return files


def assemble(args, dst):
    source, runtime, inputs, native, programs = (p.resolve(strict=True) for p in
        (args.modules, args.runtime, args.inputs, args.native, args.programs))
    meta, rows = verify(native, "linux")
    spec = check_runtime(runtime, verify_inputs(inputs), meta)
    extra = resources(getattr(args, "reference_zip", None), spec, meta)
    files = {}

    def put(key, data, checksum=None):
        path = dst / safe(key)
        h = digest(data)
        require(key not in files and (checksum is None or h == checksum), "different input " + key)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(data)
        path.chmod(mode(key))
        files[key] = h

    put("reports/RUNTIME.json", (runtime / "RUNTIME.json").read_bytes())
    put("reports/NATIVE.json", (native / "NATIVE.json").read_bytes())
    put("reports/alpine-packages.tsv", (HERE / "alpine-packages.tsv").read_bytes())
    for folder, exe in PROGRAMS.items():
        origin = programs / folder
        data = (origin / "LINK.json").read_bytes()
        link = json.loads(data)
        require(link["executable"] == exe and link["target"] == TARGET and
                link["archive_sha256"] == meta["archive_sha256"] and
                link["runtime_sha256"] == files["reports/RUNTIME.json"] and
                link["runtime"] == spec["files"] and link["linked"] >= link["required"] > 0,
                "wrong inputs for " + exe)
        binary = (origin / exe).read_bytes()
        require(binary.startswith(b"\x7fELF\x02\x01"), "wrong ELF executable")
        put("bin/" + exe, binary, link["files"][exe])
        put("reports/" + exe + ".json", data)
        for n in ("ELF.txt", "LINKED.tsv"):
            put("reports/" + exe + "-" + n, (origin / n).read_bytes(), link["files"][n])
        if exe == "everything":
            require(link["required"] == 11542 and link["direct_sha256"] == link["files"]["Everything.o"]
                    and hash_path(origin / "Everything.o") == link["direct_sha256"], "different native example")
            if "Everything.c" in link["files"]:
                require(link["files"]["Everything.c"] == EVERYTHING_C, "different C reference")
                code = (origin / "Everything.c").read_bytes()
            else:
                require(extra, "provide --reference-zip Runtime.zip for assembly-only builds")
                code = extra["Everything.c"]
            put("examples/Everything.c", code, EVERYTHING_C)
    for key, h in meta["headers"].items():
        path = runtime / "sources/sdk/lean" / key
        require(path.is_file() or key in extra, "missing SDK header, provide --reference-zip")
        data = path.read_bytes() if path.is_file() else extra[key]
        require(digest(data) == h, "header mismatch")
        if key == "version.h":
            old = b'#define LEAN_PLATFORM_TARGET "x86_64-w64-windows-gnu"'
            require(data.count(old) == 1, "unknown target header")
            data = data.replace(old, b'#define LEAN_PLATFORM_TARGET "' + TARGET.encode() + b'"')
        put("include/lean/" + key, data)
    for folder, target in [(native / "LICENSES", "modules/"), (runtime / "sources/LICENSES", "")]:
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                require(path.resolve().is_relative_to(folder), "external license file")
                put("LICENSES/" + target + path.relative_to(folder).as_posix(), path.read_bytes())
    put("LICENSES/LeanAsm/LICENSE", (HERE.parent / "LICENSE").read_bytes())
    put("LICENSES/musl/COPYRIGHT", (HERE / "musl-COPYRIGHT.txt").read_bytes().replace(b"\r\n", b"\n"),
        COPYRIGHT)
    put("LICENSES/libuv/LICENSE", (inputs / "sysroot/usr/share/licenses/libuv/LICENSE").read_bytes())
    for name in EXAMPLES:
        put("examples/" + name, (HERE.parent / "tests/export" / name).read_bytes().replace(b"\r\n", b"\n"))
    put("examples/values.txt", (" ".join(map(str, NUMBERS)) + "\n").encode())
    put("examples/numeric.txt", expected(NUMBERS))
    put("README.txt", (HERE / "Full-Guide.txt").read_bytes().replace(b"\r\n", b"\n"))
    put("Test-All.sh", (HERE / "Test-All.sh").read_bytes().replace(b"\r\n", b"\n"))
    for i, (name, path, h) in enumerate(modules(rows, source), 1):
        put(name, path.read_bytes(), h)
        if i % 10000 == 0:
            print(i, "module files verified", flush=True)
    info = dict(schema=1, target=TARGET, modules=len(rows), programs=PROGRAMS,
                module_source=hash_path(source / "OFFLINE.json"), files=dict(files))
    put("OFFLINE.json", canonical(info))
    validate(files)
    (dst / LIST).write_bytes(checksums(files))
    print("Verified", len(files), "files excluding checksums", flush=True)


def compare_manifest(files, meta, sums):
    require(meta["schema"] == 1 and meta["target"] == TARGET and meta["modules"] == 12120
            and meta["programs"] == PROGRAMS, "wrong offline build")
    require(files == {**meta["files"], "OFFLINE.json": digest(canonical(meta))}
            and "OFFLINE.json" not in meta["files"], "changed Linux payload")
    require(sums == checksums(files), "different checksum list")
    validate(files)


def check_archive(path):
    files, meta, sums = {}, None, None
    with tarfile.open(path, mode="r|gz", bufsize=1024*1024) as t:
        for item in t:
            prefix, slash, key = item.name.partition("/")
            require(prefix == PREFIX and slash and item.isfile() and not item.linkname and
                    safe(key) and key not in files and item.mode == mode(key),
                    "invalid archive entry: " + item.name)
            data = t.extractfile(item).read()
            if key == LIST:
                require(sums is None, "duplicate checksum list")
                sums = data
                continue
            if key == "OFFLINE.json":
                meta = json.loads(data)
            files[key] = digest(data)
    require(meta is not None and sums is not None, "missing archive inventory")
    compare_manifest(files, meta, sums)
    checksum = hash_path(path)
    print("Checked", len(files) + 1, "entries", checksum, flush=True)
    return meta, checksum


def pack(root, dest):
    require(not dest.exists() and not dest.is_relative_to(root), "choose a new external archive")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        tmp = Path(td) / "linux.tar.gz"
        with tmp.open("xb") as f, gzip.GzipFile(filename="", fileobj=f, mode="wb",
                                               mtime=0, compresslevel=4) as stream, \
                tarfile.open(fileobj=stream, mode="w|", format=tarfile.PAX_FORMAT,
                             bufsize=1024*1024) as t:
            for path in sorted(root.rglob("*")):
                if not path.is_file():
                    continue
                key = safe(path.relative_to(root).as_posix())
                require(path.resolve().is_relative_to(root) and not path.is_symlink(), "external file")
                info = tarfile.TarInfo(PREFIX + "/" + key)
                info.size = path.stat().st_size
                info.mode = mode(key)
                with path.open("rb") as fp:
                    t.addfile(info, fp)
        check_archive(tmp)
        tmp.rename(dest)


def main(args):
    if args.verify:
        check_archive(args.verify.resolve(strict=True))
        return
    if args.pack:
        require(args.archive is not None, "supply --archive")
        dest = args.pack.resolve(strict=True)
    else:
        dest = args.out.resolve()
        require(not dest.exists(), "choose a new --out")
        for p in (args.modules, args.runtime, args.inputs, args.native, args.programs):
            require(p and not dest.is_relative_to(p.resolve()), "separate output from all five inputs")
        dest.parent.mkdir(exist_ok=True, parents=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as td:
            kit = Path(td) / PREFIX
            kit.mkdir()
            assemble(args, kit)
            kit.rename(dest)
    if args.archive:
        pack(dest, args.archive.resolve())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    group = cli.add_mutually_exclusive_group(required=True)
    for name in ("out", "verify", "pack"):
        group.add_argument("--" + name, type=Path)
    for name in ("modules", "runtime", "inputs", "native", "programs", "archive"):
        cli.add_argument("--" + name, type=Path)
    cli.add_argument("--reference-zip", type=Path, help="matching Runtime.zip for test headers and C text")
    main(cli.parse_args())
