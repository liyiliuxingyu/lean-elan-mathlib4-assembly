#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check reassembly, relinking and an isolated second-generation SDK on Windows."""
import argparse
import json
from pathlib import Path
import shutil

from rebuilt_sdk import smoke
from rebuild_mathlib import completed_stage, read_graph, seed
from rebuild_sdk import hash_path, record, require


def read(p):
    return json.loads(p.read_bytes())


def compare_shell(src, dst, archive, utf8):
    require(not src.samefile(dst), "specify separately linked compiler directories")
    first = read(src / "LINK.json")
    second = read(dst / "LINK.json")
    require(first == second and second["executable"] == "lean.exe" and
            second["roots"] == ["Lean"] and second["archive_sha256"] == archive and
            second["required"] == second["linked"] == 2701 and
            ("utf8.o" in second["files"]) == utf8, "inconsistent link report")
    for name, checksum in second["files"].items():
        require(name == Path(name).name and hash_path(src / name) == checksum and
                hash_path(dst / name) == checksum, "link output changed: " + name)
    exe = dst / "lean.exe"
    require(not exe.samefile(src / "lean.exe"), "the two binaries are the same file")
    return exe, second["files"]["lean.exe"]


def main(args):
    native, stage, new = (p.resolve(strict=True) for p in (args.native, args.stage, args.regenerated))
    out = args.out.resolve()
    require(not out.exists(), "use a fresh --out directory")
    sdk, _, _, graph = read_graph(native)
    meta = read(native / "NATIVE.json")
    archive = hash_path(native / "libLeanAsm.a")
    require(archive == meta["archive_sha256"], "archive mismatch")
    initial = seed(stage, graph)
    config = read(stage / "STAGE.json")
    check = read(new / "RECOMPILED.json")
    require(check["kind"] == "sdk" and check["modules"] == len(sdk) and
            check["inputs"] == config and check["identical_zip"] and
            config["archive"] == check["archive"] == hash_path(new / "LeanSDK-Windows-x64.zip"),
            "SDK archive was not reproduced")
    plain, p_hash = compare_shell(args.original, args.relinked, archive, False)
    utf8, u_hash = compare_shell(args.original_utf8, args.relinked_utf8, archive, True)
    require(p_hash == hash_path(initial) != u_hash, "unexpected compiler identity")
    print("Reproduced SDK ZIP, library, and both variants of lean.exe", flush=True)
    root, files = completed_stage(stage, sdk, split=False, check_hashes=False)
    prefix = out / "isolated"
    (prefix / "bin").mkdir(parents=True)
    for src, expected in files.items():
        dst = prefix / src.relative_to(stage)
        dst.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(src, dst)
        require(hash_path(dst) == expected, "changed input " + src.name)
    print("Copied and checked", len(files), "fresh SDK files", flush=True)
    cases = {}
    for variant, exe, checksum in (("plain", plain, p_hash), ("utf8", utf8, u_hash)):
        target = prefix / "bin/lean.exe"
        shutil.copyfile(exe, target)
        require(hash_path(target) == checksum, "compiler copy mismatch")
        tmp = out / variant
        tmp.mkdir()
        cases[variant] = smoke(target, prefix, tmp, args.reserve_mib)
    c = hash_path(out / "plain/Bootstrap.c")
    require(c == hash_path(out / "utf8/Bootstrap.c"), "different generated C")
    record(out / "RESULT.json", dict(sdk_archive=check["archive"], sdk_root=root,
           sdk_modules=len(sdk), compiler_files=len(files), native=archive, plain=p_hash,
           utf8=u_hash, bootstrap_c=c, cases=cases))
    print("Isolated secondary compilers passed", sum(map(len, cases.values())), "tests", flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("stage", "regenerated", "native", "original", "relinked",
                "original-utf8", "relinked-utf8", "out"):
        cli.add_argument("--" + arg, type=Path, required=True)
    cli.add_argument("--reserve-mib", type=int, default=0)
    main(cli.parse_args())
