#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Batch recovery with LeanAsmBuild.exe or the portable lean-object.exe."""
import argparse
from contextlib import closing, nullcontext
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from assembly_export import AS_FLAGS, canonical, digest, entry, require
from assembly_only import check_archive, notice, ordered, rows_for, source, wait_memory
from native_archive import hash_path
from preassemble import LLVM
from recover_object import modules, identity
from verify_native import verify


def run_one(builder, raw, root, reserve, portable=False):
    """Only the original object is supplied to the recovery executable."""
    for attempt in range(3):
        wait_memory(reserve)
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            folder = Path(tmp)
            original, dst = folder / "input.o", folder / "output"
            original.write_bytes(raw)
            env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC") if k in os.environ}
            env.update(PATH=str(Path(env["SystemRoot"]) / "System32"),
                       TEMP=tmp, TMP=tmp, HOME=tmp, USERPROFILE=tmp)
            cmd = [builder, original, dst] if portable else [builder, "--recover", original, dst]
            try:
                proc = subprocess.run(cmd, cwd=folder, env=env,
                                      creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS |
                                      subprocess.CREATE_NO_WINDOW, stdin=subprocess.DEVNULL,
                                      capture_output=True, timeout=1800)
            except OSError as exc:
                if attempt == 2 or getattr(exc, "winerror", None) not in (8, 14, 1455):
                    raise
            else:
                if proc.returncode == 0:
                    if portable:
                        require(dst.is_file() and original.read_bytes() == raw, "input changed or missing assembly")
                        return dst.read_bytes()
                    require(b"MATCH" in proc.stdout and b"OK " in proc.stdout and
                            {p.name for p in dst.iterdir()} ==
                            {"Direct.obj", "Program.o", "Program.s", "Program.disasm.txt"},
                            "incomplete native recovery")
                    require(raw == (dst / "Direct.obj").read_bytes() == original.read_bytes(),
                            "input changed")
                    identity(raw, (dst / "Program.o").read_bytes(), "windows")
                    return (dst / "Program.s").read_bytes()
                if attempt == 2 or (proc.returncode not in (0xC0000017, 0xC000012D, 0xC0000142)
                                    and b"preceding command failed" not in proc.stderr
                                    and b"memory is unavailable" not in proc.stderr):
                    raise ValueError(f"exit {proc.returncode}: {proc.stdout[:180]!r} {proc.stderr[:300]!r}")
        time.sleep(6)
    raise RuntimeError("could not launch native recovery")


def recover(args):
    builder = args.builder.resolve(strict=True)
    native = args.native.resolve(strict=True)
    out = args.out.resolve()
    cache = args.cache.resolve() if args.cache else None
    require(os.name == "nt" and 1 <= args.jobs <= 8 and 0 <= args.reserve_mib <= 1048576,
            "use Windows and valid worker limits")
    lib = args.portable_llvm.resolve(strict=True) if args.portable_llvm else None
    protected = (native, builder.parent, lib.parent) if lib else (native, builder.parent)
    require(not out.exists() and not any(out.is_relative_to(p) for p in protected), "use new output")
    if cache:
        require(not any(cache.is_relative_to(p) or p.is_relative_to(cache) for p in protected)
                and not out.is_relative_to(cache) and not cache.is_relative_to(out), "use separate cache")
    meta, rows = verify(native, "windows")
    raw = (native / "NATIVE.json").read_bytes()
    table = (native / "MODULES.tsv").read_bytes()
    require(json.loads(raw) == meta and rows_for(meta, table) == rows, "inconsistent metadata")
    driver = hash_path(builder)
    spec = dict(schema=1, native=digest(raw), assembler=AS_FLAGS, licenses={}, sources={},
                recovery=dict(schema=1, input="native-objects", builder_sha256=driver))
    counts = Counter()
    out.parent.mkdir(parents=True, exist_ok=True)
    if cache:
        cache.mkdir(parents=True, exist_ok=True)
    # LLVM runs only in the validation process. It assembles the result from
    # scratch, including cache hits. lean-object itself requires no LLVM.
    validator = closing(LLVM(lib, "windows")) if lib else nullcontext()
    with validator as api, tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        root = Path(tmp)
        archive = root / "sources.zip"

        def unit(pair):
            row, obj = pair
            mod, h = row[0], row[5]
            try:
                if cache:
                    item = cache / driver / h[:2] / h
                    require(item.resolve().is_relative_to(cache), "external cache entry")
                    if item.exists():
                        code = (item / "Program.s").read_bytes()
                        receipt = json.loads((item / "receipt.json").read_bytes())
                        require(receipt == dict(builder=driver, source=digest(code), object=h),
                                "invalid source cache")
                        if api:
                            identity(obj, api.assemble(code), "windows")
                        return row, code, True
                code = run_one(builder, obj, root, args.reserve_mib, bool(api))
                if api:
                    identity(obj, api.assemble(code), "windows")
                if cache:
                    item.parent.mkdir(parents=True, exist_ok=True)
                    with tempfile.TemporaryDirectory(dir=item.parent) as td:
                        done = Path(td) / "done"
                        done.mkdir()
                        (done / "Program.s").write_bytes(code)
                        (done / "receipt.json").write_bytes(canonical(
                            dict(builder=driver, source=digest(code), object=h)))
                        done.rename(item)
                return row, code, False
            except Exception as exc:
                raise RuntimeError(f"{mod}: {exc}") from exc

        with zipfile.ZipFile(archive, "x") as z:
            entry(z, "NATIVE.json", raw)
            entry(z, "MODULES.tsv", table)
            for p in sorted((native / "LICENSES").rglob("*")):
                if p.is_file():
                    require(p.resolve().is_relative_to(native), "external notice")
                    key, data = notice(p.relative_to(native).as_posix()), p.read_bytes()
                    entry(z, key, data)
                    spec["licenses"][key] = digest(data)
            for i, (row, code, hit) in enumerate(ordered(modules(native, rows), args.jobs, unit), 1):
                require(b"\n" + row[4].encode("ascii") + b":" in code and b".incbin" not in code,
                        "bad recovered module: " + row[0])
                key = source(row[0])
                spec["sources"][key] = digest(code)
                entry(z, key, code)
                counts.update(objects=1, cached=int(hit), assembly_bytes=len(code))
                if i == 1 or i % 50 == 0 or i == len(rows):
                    print(i, "/", len(rows), "checked,", counts["cached"], "cached,", row[0], flush=True)
            require(hash_path(builder) == driver and counts["objects"] == len(rows), "recovery changed")
            spec["recovery"]["objects"] = counts["objects"]
            spec["recovery"]["assembly_bytes"] = counts["assembly_bytes"]
            entry(z, "ASSEMBLY.json", canonical(spec))
        check_archive(archive)
        archive.rename(out)
    print(driver, dict(counts), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("builder", "native", "out"):
        p.add_argument("--" + key, type=Path, required=True)
    p.add_argument("--portable-llvm", type=Path, metavar="LIBLLVM",
                   help="run lean-object.exe as --builder and verify using a separate LLVM 23 assembler")
    p.add_argument("--cache", type=Path, help="optional trusted local source cache")
    p.add_argument("--jobs", type=int, default=2)
    p.add_argument("--reserve-mib", type=int, default=4096)
    recover(p.parse_args())
