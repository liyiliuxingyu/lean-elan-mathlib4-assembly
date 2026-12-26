#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Assemble every recovered source with lean-assemble, independently of LLVM."""
import argparse
from collections import Counter
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from assembly_export import canonical, digest, require
from assembly_only import (ModuleArchive, cache_object, catalog, checked_source,
                           ordered, wait_memory)
from native_archive import hash_path


def assemble(exe, code, root, reserve):
    """The only input file in each working directory is its assembly text."""
    for attempt in range(3):
        wait_memory(reserve)
        with tempfile.TemporaryDirectory(dir=root) as td:
            base = Path(td)
            src, obj = base / "module.s", base / "module.o"
            src.write_bytes(code)
            flags = 0
            env = dict(PATH="", HOME=td, TEMP=td, TMP=td, TMPDIR=td)
            if os.name == "nt":
                flags = subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW
                env.update(SystemRoot=os.environ["SystemRoot"], WINDIR=os.environ["SystemRoot"],
                           USERPROFILE=td, PATH=str(Path(os.environ["SystemRoot"]) / "System32"))
            try:
                r = subprocess.run([exe, src, obj], stdin=subprocess.DEVNULL, cwd=td,
                                   timeout=1800, env=env, capture_output=True, creationflags=flags)
            except OSError as exc:
                if attempt == 2 or getattr(exc, "winerror", None) not in (8, 14, 1455):
                    raise
            else:
                if not r.returncode:
                    require(src.read_bytes() == code and obj.is_file() and not obj.is_symlink(),
                            "input changed or output missing")
                    return obj.read_bytes()
                if attempt == 2 or (r.returncode not in (0xc0000017, 0xc000012d, 0xc0000142)
                                    and b"out of memory" not in r.stderr):
                    raise ValueError(f"exit {r.returncode}: {r.stderr[:320]!r}")
        time.sleep(6)
    raise RuntimeError("assembler could not run")


def build(args):
    exe = args.exe.resolve(strict=True)
    archive = args.archive.resolve(strict=True)
    cache = args.cache.resolve()
    require(1 <= args.jobs <= 16 and 0 <= args.reserve_mib <= 1048576, "bad worker limits")
    require(exe.is_file() and not any(p.is_relative_to(cache) for p in (archive, exe))
            and not cache.is_relative_to(exe.parent), "use separate input, tool and cache paths")
    require(hash_path(archive) == args.sha256, "wrong source archive digest")
    driver = hash_path(exe)
    with ModuleArchive(archive) as z:
        meta, rows, spec = catalog(z)
        platform = "windows" if os.name == "nt" else "linux"
        require(meta["platform"] == platform and spec.get("recovery", {}).get("objects") == len(rows),
                "use the recovered source archive for the host platform")
        # Deliberately no fallback or cache hits. The fresh directory remains
        # inspectable if a worker fails. Only a complete pass has a receipt.
        cache.mkdir(parents=True)
        counts = Counter()
        with tempfile.TemporaryDirectory(dir=cache) as root:
            def unit(row):
                name, checksum = row[0], row[5]
                try:
                    code = checked_source(z, spec, row)
                    data = assemble(exe, code, root, args.reserve_mib)
                    require(digest(data) == checksum, "assembled object differs")
                    folder = cache / checksum[:2]
                    require(folder.resolve().is_relative_to(cache), "external cache path")
                    folder.mkdir(exist_ok=True)
                    cache_object(folder / (checksum + ".o"), data, checksum, name)
                    return len(code), len(data)
                except Exception as exc:
                    raise RuntimeError(f"{name}: {exc}") from exc

            for i, (a, b) in enumerate(ordered(rows, args.jobs, unit), 1):
                counts.update(objects=1, assembly_bytes=a, object_bytes=b)
                if i == 1 or i % 250 == 0 or i == len(rows):
                    print(platform, i, "/", len(rows), "exact", rows[i-1][0], flush=True)
        require(hash_path(exe) == driver and hash_path(archive) == args.sha256
                and counts["objects"] == len(rows)
                and counts["assembly_bytes"] == spec["recovery"]["assembly_bytes"],
                "input changed or incomplete run")
        report = dict(schema=1, platform=platform, source_sha256=args.sha256,
                      assembler_sha256=driver, modules_sha256=meta["modules_sha256"],
                      expected_library_sha256=meta["archive_sha256"], **counts)
        with (cache / "ASSEMBLED.json").open("xb") as f:
            f.write(canonical(report))
        print(report, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--sha256", required=True)
    p.add_argument("--exe", type=Path, required=True, help="trusted native lean-assemble")
    p.add_argument("--cache", type=Path, required=True, help="new object cache directory")
    p.add_argument("--jobs", type=int, default=2)
    p.add_argument("--reserve-mib", type=int, default=4096)
    build(p.parse_args())
