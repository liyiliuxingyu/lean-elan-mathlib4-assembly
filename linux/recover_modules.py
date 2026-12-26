#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Recover the verified Linux Native tree by invoking the standalone assembly reader."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from assembly_export import AS_FLAGS, canonical, digest, entry, require
from assembly_only import catalog, check_archive, notice, ordered, rows_for, source
from native_archive import hash_path
from recover_object import modules
from verify_native import verify


def run_one(exe, raw, folder):
    with tempfile.TemporaryDirectory(dir=folder) as path:
        path = Path(path)
        obj = path / "input.o"
        obj.write_bytes(raw)
        result = subprocess.run([exe, obj, "-"], cwd=path, capture_output=True, timeout=1800,
                                env={"LC_ALL": "C", "PATH": "/nonexistent"}, stdin=subprocess.DEVNULL)
        require(result.returncode == 0 and not result.stderr,
                f"ELF recovery failed: {result.returncode}, {result.stderr[:200]!r}")
        require(obj.read_bytes() == raw, "input changed")
        return result.stdout


def recover(args):
    exe = args.exe.resolve(strict=True)
    native = args.native.resolve(strict=True)
    ref = args.reference.resolve(strict=True)
    out = args.out.resolve()
    require(1 <= args.jobs <= 8 and not out.exists() and not out.is_relative_to(native),
            "use 1..8 jobs and a fresh output path outside Native")
    expected = json.loads((ROOT / "tests/export/OBJECT-RESULTS.json").read_bytes())["results"]["Linux"]
    require(hash_path(ref) == expected["archive_sha256"], "reference SHA-256 mismatch")
    meta, rows = verify(native, "linux")
    raw = (native / "NATIVE.json").read_bytes()
    table = (native / "MODULES.tsv").read_bytes()
    require(json.loads(raw) == meta and rows_for(meta, table) == rows, "metadata changed")
    # Only take hashes from the previously verified archive. Do not read
    # its .s members. Every source byte must come from the new executable.
    with zipfile.ZipFile(ref) as z:
        old, original, manifest = catalog(z)
        require(meta == old and rows == original, "reference targets a different build")
    driver = hash_path(exe)
    spec = dict(schema=1, native=digest(raw), assembler=AS_FLAGS, licenses={}, sources={},
                recovery=dict(schema=1, input="native-objects", builder_sha256=driver))
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder = Path(tmp)
        archive = folder / "sources.zip"

        def unit(pair):
            row, obj = pair
            key = source(row[0])
            try:
                data = run_one(exe, obj, folder)
                sha = digest(data)
                require(sha == manifest["sources"][key], "recovered assembly differs")
                return key, data, sha
            except Exception as exc:
                raise RuntimeError(f"{row[0]}: {exc}") from exc

        total = 0
        with zipfile.ZipFile(archive, "x") as z:
            entry(z, "NATIVE.json", raw)
            entry(z, "MODULES.tsv", table)
            for p in sorted((native / "LICENSES").rglob("*")):
                if p.is_file():
                    require(p.resolve().is_relative_to(native), "external license")
                    key, data = notice(p.relative_to(native).as_posix()), p.read_bytes()
                    entry(z, key, data)
                    spec["licenses"][key] = digest(data)
            it = ordered(modules(native, rows), args.jobs, unit)
            for i, (key, code, sha) in enumerate(it, 1):
                spec["sources"][key] = sha
                entry(z, key, code)
                total += len(code)
                if i == 1 or i % 100 == 0 or i == len(rows):
                    print(i, "/", len(rows), "checked,", key, flush=True)
            require(hash_path(exe) == driver and spec["sources"] == manifest["sources"] and
                    spec["licenses"] == manifest["licenses"], "incomplete recovery or mismatched licenses")
            spec["recovery"].update(objects=len(rows), assembly_bytes=total)
            entry(z, "ASSEMBLY.json", canonical(spec))
        check_archive(archive)
        archive.rename(out)
    print("Linux ELF reader SHA-256", driver, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for flag in ("exe", "native", "reference", "out"):
        p.add_argument("--" + flag, type=Path, required=True)
    p.add_argument("--jobs", type=int, default=2)
    recover(p.parse_args())
