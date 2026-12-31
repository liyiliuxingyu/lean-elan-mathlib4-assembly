#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independent checks for the assembly release verifier. No toolchain is launched by it."""
import argparse
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "windows"))
from verify_build import PROFILE, PROGRAM, records, build
from rebuild_sdk import require, digest


def check_catalog(catalog):
    table = records(catalog)
    require(".zero 80" in table and "archives:" in table and "manifests:" in table,
            "missing catalog guard")
    for field, value in (("sha256", "0" * 63), ("bytes", True), ("label", "x\n.byte 0"),
                         ("archive", "../test"), ("extra", 2)):
        bad = deepcopy(catalog)
        bad["packages"][0][field] = value
        try:
            records(bad)
        except ValueError:
            continue
        raise AssertionError(field)
    print("Catalog rejected malformed fields", flush=True)


def fixture(root):
    names = {"Elan-Rebuild/Unit.s": b"Elan\n",
             "Lean-Rebuild/资料 空格.s": b"Lean\n",
             "Lean-Builder/Other.s": b"outside the two kits\n",
             "Extra.txt": b"",
             "Bin/one.ExE": b"first executable",
             "Bin/二号.DLL": b"second library",
             "Bin/ignored.exe.txt": b"not an executable",
             "Obj/One.O": b"o",
             "Obj/二 号.ObJ": b"obj",
             "Obj/ignored.o.txt": b"not an object",
             "Obj/aXobj": b"no dot",
             "Obj/aa.oo": b"wrong suffix",
             "code/普通.LeAn": b"def main := 0",
             "code/two.lean": b"def main := 1",
             "code/一.C": b"int n;",
             "code/two.c": b"int m;",
             "code/ignored.c.txt": b"not C",
             "code/sourceXlean": b"no dot",
             "code/q.olean": b"not a .lean source",
             "模块/公开.OLean.SeRver": b"server",
             "模块/证明.OLEAN.PRIVATE": b"proof",
             "模块/bad.olean.private.txt": b"extra suffix",
             "模块/bad.oleanXserver": b"missing dot",
             "模块/bad.olean.privateX": b"wrong length",
             "模块/badXolean": b"wrong punctuation",
             "模块/.olean": b"no stem",
             "库/Core.A": b"archive",
             "库/二号.LiB": b"library",
             "库/problem.lib.txt": b"not a library",
             "库/otherXlib": b"missing dot",
             "库/other.a.a.txt": b"invalid suffix",
             "库/.a": b"no stem",
             "code/Member.cpp": b"not C",
             "z": b"short",
             "Bin/aXexe": b"no dot"}
    for k, data in names.items():
        path = root / k
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    body = "".join(f"{digest(data)}  {k}\n" for k, data in sorted(names.items())).encode()
    (root / "SHA256SUMS.txt").write_bytes(body)
    sample = b"assembly release check\n"
    meta = dict(schema=1, packages=[dict(label="Test", archive="Test.zip",
                sha256=digest(sample), bytes=len(sample), folder="LeanAsm", paired=True,
                manifest="SHA256SUMS.txt", files=len(names), sources=2, programs=2, objects=2,
                lean_files=2, c_files=2, module_files=3, libraries=2,
                list_sha256=digest(body), list_bytes=len(body))])
    return body, names, sample, meta


def command(program, cwd, *args, code=0, marker=b""):
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC") if k in os.environ}
    env.update(PATH="", TEMP=str(cwd), TMP=str(cwd))
    result = subprocess.run([str(program), "--batch", *args], cwd=cwd, env=env,
                            stdin=subprocess.DEVNULL, capture_output=True, timeout=1800,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    require(result.returncode == code and marker in result.stdout and not result.stderr and
            (code == 0 or b"PASS" not in result.stdout),
            repr((args, result.returncode, result.stdout[-360:], result.stderr[-120:])))
    return result.stdout


def fixtures(work):
    root = work / "空格 & (1)!"
    manifest, data, example, catalog = fixture(root)
    exe = work / PROGRAM
    check_catalog(catalog)
    for key in ("programs", "objects", "lean_files", "c_files", "module_files", "libraries"):
        for count in (-1, 0, True, len(data), 2**24, 2**31, "two"):
            bad = deepcopy(catalog)
            bad["packages"][0][key] = count
            try:
                records(bad)
            except ValueError:
                continue
            raise AssertionError((key, count))
    standalone = root / "Elan-Rebuild"
    plain = f'{digest(data["Elan-Rebuild/Unit.s"])}  Unit.s\n'.encode()
    (standalone / "SHA256SUMS").write_bytes(plain)
    catalog["packages"].append(dict(label="Bare", archive="Bare.zip", sha256=digest(b"bare"),
        bytes=4, folder="Lean-Rebuild", manifest="SHA256SUMS", files=1, sources=1,
        list_sha256=digest(plain), list_bytes=len(plain), paired=False))
    build(exe, catalog)
    archive = work / "任意 名称.zip"
    archive.write_bytes(example)

    def check(*args, **opts):
        return command(exe, work, *args, **opts)

    check("--help", marker=b"VerifyAssembly / Windows x64")
    check(code=2)
    check("--bad", root, code=2)
    check("--objects", archive, code=2)
    check("--objects", standalone, code=1, marker=b"no object selection")
    for opt in ("--lean", "--c", "--modules", "--libraries"):
        check(opt, archive, code=2)
        check(opt, standalone, code=1, marker=b"selection")
    check("--sources", archive, code=2)
    check("--programs", archive, code=2)
    check("--programs", standalone, code=1, marker=b"no EXE/DLL selection")
    check("--sum", root, code=2)
    check(work / "missing", code=1, marker=b"FAIL")
    check(work, code=1, marker=b"unrecognized manifest")
    check(archive, marker=b"PASS - archive matches Test")
    archive.write_bytes(b"!" + example[1:])
    check(archive, code=1, marker=b"unknown or changed")
    for size in (0, 1, 55, 56, 63, 64, 65, 524287, 524288, 524289, 1048591):
        block = (bytes(range(256)) * ((size + 255) // 256))[:size]
        archive.write_bytes(block)
        check("--sum", archive, marker=b"SHA-256 " + hashlib.sha256(block).hexdigest().encode())
    print("Checked archive identity, CLI and eleven hash lengths", flush=True)
    check(standalone, marker=b"listed files verified: 1")
    check("--sources", standalone, marker=b"assembly sources verified: 1")
    check(root, marker=f"listed files verified: {len(data)}".encode())
    check("--sources", root, marker=b"assembly sources verified: 2")
    check("--programs", root, marker=b"EXE and DLL files verified: 2")
    check("--objects", root, marker=b"object files verified: 2")
    for opt, other, title, paths in (
            ("--modules", "--libraries", "module", ["code/q.olean", "模块/公开.OLean.SeRver", "模块/证明.OLEAN.PRIVATE"]),
            ("--libraries", "--modules", "library", ["库/Core.A", "库/二号.LiB"])):
        check(opt, root, marker=f"{title} files verified: {len(paths)}\r\n".encode())
        for name in paths:
            path = root / name
            saved = root / "saved"
            path.rename(saved)
            check(opt, root, code=1, marker=name.encode())
            saved.rename(path)
            path.write_bytes(b"changed")
            check(opt, root, code=1, marker=name.encode())
            check(other, root, marker=b"files verified")
            check("--lean", root, marker=b"Lean files verified: 2")
            check(root, code=1, marker=name.encode())
            path.write_bytes(data[name])
    for name in ("模块/bad.olean.private.txt", "模块/bad.oleanXserver", "模块/bad.olean.privateX",
                 "模块/badXolean", "模块/.olean", "库/problem.lib.txt", "库/otherXlib", "库/other.a.a.txt", "库/.a"):
        path = root / name
        path.write_bytes(b"changed")
        check("--modules", root, marker=b"module files verified: 3")
        check("--libraries", root, marker=b"library files verified: 2")
        check(root, code=1, marker=name.encode())
        path.write_bytes(data[name])
    print("PASS - compiled module and library modes, private and server suffixes, missing and altered files")
    for opt, other, label, paths in (("--lean", "--c", b"Lean", ["code/普通.LeAn", "code/two.lean"]),
                                     ("--c", "--lean", b"C", ["code/一.C", "code/two.c"])):
        check(opt, root, marker=label+b" files verified: 2")
        for name in paths:
            path = root/name
            saved = root/"moved"
            path.rename(saved)
            check(opt, root, code=1, marker=name.encode())
            saved.rename(path)
            path.write_bytes(b"changed")
            check(opt, root, code=1, marker=name.encode())
            check(other, root, marker=b"files verified: 2")
            check("--sources", root, marker=b"assembly sources verified: 2")
            check(root, code=1, marker=name.encode())
            path.write_bytes(data[name])
    for name in ("code/ignored.c.txt", "code/sourceXlean", "code/q.olean", "code/Member.cpp"):
        (root/name).write_bytes(b"changed")
        check("--lean", root, marker=b"Lean files verified: 2")
        check("--c", root, marker=b"C files verified: 2")
        check(root, code=1, marker=name.encode())
        (root/name).write_bytes(data[name])
    print("PASS - Lean and C modes, mixed case, exact suffix, Unicode, missing and changed sources")
    for name in ("Obj/One.O", "Obj/二 号.ObJ"):
        path = root / name
        saved = root / "moved"
        path.rename(saved)
        check("--objects", root, code=1)
        saved.rename(path)
        path.write_bytes(b"changed")
        check("--objects", root, code=1, marker=name.encode())
        check("--programs", root, marker=b"EXE and DLL files verified: 2")
        check("--sources", root, marker=b"assembly sources verified: 2")
        check(root, code=1, marker=name.encode())
        path.write_bytes(data[name])
    for name in ("Bin/one.ExE", "Bin/二号.DLL"):
        path = root / name
        path.write_bytes(b"changed")
        check("--programs", root, code=1, marker=name.encode())
        check("--sources", root, marker=b"assembly sources verified: 2")
        check(root, code=1, marker=name.encode())
        path.write_bytes(data[name])
    for name in ("Bin/ignored.exe.txt", "Bin/aXexe", "Obj/ignored.o.txt", "Obj/aXobj", "Obj/aa.oo", "z"):
        path = root / name
        path.write_bytes(b"ignored in this mode")
        check("--objects", root, marker=b"object files verified: 2")
        check("--programs", root, marker=b"EXE and DLL files verified: 2")
        check(root, code=1, marker=name.encode())
        path.write_bytes(data[name])
    first = "Lean-Rebuild/资料 空格.s"
    (root / first).write_bytes(b"changed")
    check("--programs", root, marker=b"EXE and DLL files verified: 2")
    check("--sources", root, code=1, marker=first.encode())
    check(root, code=1, marker=first.encode())
    (root / first).write_bytes(data[first])
    extra = root / "Extra.txt"
    extra.write_bytes(b"new")
    check("--sources", root, marker=b"assembly sources verified: 2")
    check(root, code=1, marker=b"Extra.txt")
    extra.rename(root / "edited.txt")
    check(root, code=1, marker=b"Extra.txt")
    check("--sources", root, marker=b"assembly sources verified: 2")
    extra.write_bytes(b"")
    check(root, marker=f"listed files verified: {len(data)}".encode())
    index = root / "SHA256SUMS.txt"
    index.write_bytes(manifest[:66] + b"../" + manifest[69:])
    check(root, code=1, marker=b"unrecognized manifest")
    check("--sources", root, code=1, marker=b"unrecognized manifest")
    check("--programs", root, code=1, marker=b"unrecognized manifest")
    check("--objects", root, code=1, marker=b"unrecognized manifest")
    check("--lean", root, code=1, marker=b"unrecognized manifest")
    check("--c", root, code=1, marker=b"unrecognized manifest")
    index.write_bytes(manifest)
    index.rename(root / "SHA256SUMS")
    check(root, code=1, marker=b"unrecognized manifest")
    require((root / "edited.txt").read_bytes() == b"new", "checker changed local contents")
    print("PASS - EXE/DLL counts, .o and .obj selection, mixed case, Unicode, selective reads and changed inputs")
    print("Checked both directories, selective checks, Unicode, missing files and changed lists",
          flush=True)


def release(exe, inputs, work):
    data = json.loads(PROFILE.read_bytes())
    check_catalog(data)
    table = {row["sha256"]: row for row in data["packages"]}
    manifests = {row["list_sha256"]: row for row in data["packages"] if "manifest" in row}
    command(exe, work, "--help", marker=b"VerifyAssembly / Windows x64")
    for path in inputs:
        if path.is_file():
            with path.open("rb") as src:
                h = hashlib.file_digest(src, "sha256").hexdigest()
            item = table[h]
            require(item["bytes"] == path.stat().st_size, "wrong file size")
            result = command(exe, work, path, marker=b"PASS - archive matches " + item["label"].encode())
            require(h.encode() in result, "checksum differs")
        else:
            listing = path / "SHA256SUMS.txt"
            if not listing.exists():
                listing = path / "SHA256SUMS"
            item = manifests[digest(listing.read_bytes())]
            if "programs" in item:
                command(exe, work, "--programs", path,
                        marker=f'EXE and DLL files verified: {item["programs"]}\r\n'.encode())
            if "objects" in item:
                command(exe, work, "--objects", path,
                        marker=f'object files verified: {item["objects"]}\r\n'.encode())
            else:
                command(exe, work, "--objects", path, code=1, marker=b"no object selection")
            for key, opt, title in (("lean_files", "--lean", "Lean"), ("c_files", "--c", "C"),
                                    ("module_files", "--modules", "module"), ("libraries", "--libraries", "library")):
                if key in item:
                    command(exe, work, opt, path, marker=f"{title} files verified: {item[key]}\r\n".encode())
                else:
                    command(exe, work, opt, path, code=1, marker=b"selection")
            if item["sources"]:
                command(exe, work, "--sources", path,
                        marker=f'assembly sources verified: {item["sources"]}\r\n'.encode())
            else:
                command(exe, work, "--sources", path, code=1, marker=b"no source selection")
            command(exe, work, path, marker=f'listed files verified: {item["files"]}\r\n'.encode())
        print("Matched", item["label"], path.name, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fixtures", action="store_true", help="build and test an independent mini kit")
    p.add_argument("--exe", type=Path, help="check a freshly built release verifier")
    p.add_argument("inputs", type=Path, nargs="*", help="published archives or clean directories")
    opts = p.parse_args()
    if opts.inputs and not opts.exe:
        p.error("release inputs require --exe")
    if not opts.fixtures and not opts.exe:
        check_catalog(json.loads(PROFILE.read_bytes()))
    else:
        with tempfile.TemporaryDirectory(prefix="check-kit-") as tmp:
            work = Path(tmp).resolve()
            if opts.fixtures:
                fixtures(work)
            if opts.exe:
                release(opts.exe.resolve(strict=True),
                        [path.resolve(strict=True) for path in opts.inputs], work)
