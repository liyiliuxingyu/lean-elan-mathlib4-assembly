#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare every nonidentical private module from two trusted 4.39 offline kits."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "windows"))
from rebuild_sdk import hash_path, record, require, wait_memory


def selected(diff):
    files = diff["other_differences"]
    require(len(files) == len(set(files)) and not diff["only_version_or_commit"]
            and all(re.fullmatch(r"(?:[\w']+/)*[\w']+\.olean\.private", k) for k in files),
            "expected private module differences only")
    count = sum(diff["counts"].values())
    require(count == diff["files"] == sum(diff["raw_identical"].values()) + len(files)
            and diff["counts"][".olean.private"] == len(files) + diff["raw_identical"][".olean.private"],
            "inconsistent difference totals")
    return files


def parse(data):
    pattern = rb"(\d+) constants (\d+) theorems 0 different 0 types 0 values 0 rules"
    match = re.fullmatch(pattern, data.strip())
    require(match and int(match[1]) >= int(match[2]), "declaration comparison did not pass")
    return dict(constants=int(match[1]), theorems=int(match[2]))


def compare(args):
    kit, ref = (p.resolve(strict=True) for p in (args.kit, args.reference))
    diff = json.loads(args.diff.read_bytes())
    keys = selected(diff)
    checks = {}
    src = HERE / "ComparePrivate.lean"
    exe = kit / "bin/lean.exe"
    installed = [json.loads((p / "OFFLINE.json").read_bytes())["files"] for p in (ref, kit)]
    require(hash_path(exe) == installed[1]["bin/lean.exe"], "different compiler")
    require(kit != ref and not args.out.exists() and 0 <= args.reserve_mib <= 1048576,
            "choose different kits, a new report and a valid memory reserve")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent.resolve()) as td:
        env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC") if k in os.environ}
        env.update(TEMP=td, TMP=td, HOME=td, USERPROFILE=td, LEAN_NUM_THREADS="1", LEAN_SYSROOT=str(kit),
                   PATH=os.pathsep.join(map(str, (kit/"bin", Path(env["SystemRoot"])/"System32"))))

        def lean(*paths):
            wait_memory(args.reserve_mib)
            p = subprocess.run([exe, "-j1", "--run", src, *paths], cwd=td, env=env, stdin=subprocess.DEVNULL,
                               capture_output=True, timeout=1200, creationflags=subprocess.CREATE_NO_WINDOW |
                               subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            require(not p.returncode and not p.stderr, f"comparison failed {p.returncode}: "
                    f"{p.stdout[-600:]!r} {p.stderr[-600:]!r}")
            return p.stdout

        require(lean("--self-test").strip() == b"strict expression comparison passed", "control failed")
        for key in keys:
            name = "lib/lean/" + key.removesuffix(".private")
            for suffix in ("", ".server", ".private"):
                path = name + suffix
                values = []
                for folder, catalog in zip((ref, kit), installed):
                    file = (folder / path).resolve(strict=True)
                    require(file.is_relative_to(folder) and hash_path(file) == catalog[path], "changed part " + path)
                    values.append(catalog[path])
                require((values[0] != values[1]) == (suffix == ".private"), "unexpected part difference")
            stats = parse(lean(ref / name, kit / name))
            checks[key] = dict(reference=values[0], rebuilt=values[1], **stats)
            print(key, stats, flush=True)
    return dict(schema=1, compiler=hash_path(exe), comparison=hash_path(args.diff), files=checks,
                totals={k: sum(row[k] for row in checks.values()) for k in ("constants", "theorems")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("kit", "reference", "diff", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--reserve-mib", type=int, default=4096)
    args = parser.parse_args()
    result = compare(args)
    record(args.out, result)
    print("Verified", len(result["files"]), "files", result["totals"])
