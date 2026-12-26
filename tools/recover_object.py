#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Recover Intel assembly from trusted Lean COFF / ELF64 objects, then reassemble it."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile
import zipfile

from assembly_export import AS_FLAGS, TRIPLE, canonical, digest, entry, normalize, require
from assembly_only import check_archive, notice, rows_for, run, source, wait_memory
from native_archive import hash_path
from verify_native import verify
from x86_recovery import Decoder

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "windows"), str(ROOT / "linux")]
LIMIT = 128 * 1024**2


def reader(platform):
    if platform == "windows":
        from recover_coff import recover
    else:
        from recover_elf import recover
    return recover


def identity(raw, assembled, platform):
    expected = normalize(raw, platform)
    actual = normalize(assembled, platform)
    if actual != expected:
        pos = next((i for i, (a, b) in enumerate(zip(expected, actual)) if a != b),
                   min(len(expected), len(actual)))
        raise ValueError(f"reassembly changed object at byte {pos} ({len(expected)} -> {len(actual)})")
    return actual


def single(args, path, out, llvm):
    require(path.is_file() and 0 < path.stat().st_size <= LIMIT, "input object size")
    raw = path.read_bytes()
    platform = "windows" if raw.startswith(b"\x64\x86") else "linux"
    normalize(raw, platform)
    tool_dir = args.clang_dir.resolve(strict=True) if args.clang_dir else llvm.parent
    require(not out.is_relative_to(tool_dir), "separate output and tool directory")
    ctx = tool_dir, args.reserve_mib
    decoder = Decoder(llvm, platform)
    try:
        assembly, totals = reader(platform)(raw, decoder)
    finally:
        decoder.close()
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst = Path(tmp) / "result"
        dst.mkdir()
        (dst / "code.s").write_bytes(assembly)
        run(ctx, dst, "clang", ["-cc1as", "-triple", TRIPLE[platform], *AS_FLAGS,
                                 "-o", "code.o", "code.s"])
        data = identity(raw, (dst / "code.o").read_bytes(), platform)
        (dst / "code.o").write_bytes(data)
        listing = run(ctx, dst, "llvm-objdump", ["-dr", "--x86-asm-syntax=intel", "code.o"])
        (dst / "code.disasm.txt").write_bytes(listing)
        result = dict(schema=1, platform=platform, llvm=decoder.version, target=TRIPLE[platform],
                      input_sha256=digest(raw), output_sha256=digest(data), raw_equal=raw == data,
                      normalized_equal=True, source_sha256=digest(assembly), totals=totals)
        (dst / "RECOVERY.json").write_bytes(canonical(result))
        dst.rename(out)
    print(canonical(result).decode().strip())


def modules(native, rows):
    """Read the verified GNU archive in order, interleaving the five standalone drivers."""
    with (native / "libLeanAsm.a").open("rb") as stream:
        require(stream.read(8) == b"!<arch>\n", "wrong archive signature")

        def header():
            h = stream.read(60)
            require(len(h) == 60 and h[58:] == b"\x60\n" and h[48:58].strip().isdigit(),
                    "bad ar header")
            return h[:16].rstrip().decode("ascii"), int(h[48:58])

        key, size = header()
        require(key in ("/", "/SYM64/") and 0 < size <= 512 * 1024**2, "missing symbol index")
        stream.seek(size + size % 2, 1)
        for row in rows:
            name = row[3]
            if name.startswith("programs/"):
                file = (native / name).resolve(strict=True)
                require(file.is_relative_to(native) and file.stat().st_size <= LIMIT, "invalid driver")
                raw = file.read_bytes()
            else:
                key, size = header()
                require(key == name + "/" and 0 < size <= LIMIT, "wrong ar member: " + name)
                raw = stream.read(size)
                require(len(raw) == size and (not size % 2 or stream.read(1) == b"\n"),
                        "truncated ar member")
            require(digest(raw) == row[5], "object changed: " + row[0])
            yield row, raw
        require(not stream.read(1), "trailing ar member")


def pack(args, native, out, llvm):
    require(not out.is_relative_to(native), "keep the archive outside its inputs")
    meta, rows = verify(native)
    platform = meta["platform"]
    table = (native / "MODULES.tsv").read_bytes()
    manifest = (native / "NATIVE.json").read_bytes()
    require(json.loads(manifest) == meta and rows_for(meta, table) == rows, "changed metadata")
    recover = reader(platform)
    decoder = Decoder(llvm, platform)
    totals = Counter()
    spec = dict(schema=1, native=digest(manifest), assembler=AS_FLAGS, sources={}, licenses={},
                recovery=dict(schema=1, llvm=decoder.version, input="native-objects", totals=totals))
    try:
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            path = Path(tmp) / "assembly.zip"
            with zipfile.ZipFile(path, "x") as z:
                entry(z, "NATIVE.json", manifest)
                entry(z, "MODULES.tsv", table)
                for file in sorted((native / "LICENSES").rglob("*")):
                    if file.is_file():
                        require(file.resolve().is_relative_to(native), "external license")
                        name = notice(file.relative_to(native).as_posix())
                        data = file.read_bytes()
                        spec["licenses"][name] = digest(data)
                        entry(z, name, data)
                for i, (row, raw) in enumerate(modules(native, rows), 1):
                    wait_memory(args.reserve_mib)
                    key = source(row[0])
                    try:
                        code, counts = recover(raw, decoder)
                        require(b"\n" + row[4].encode("ascii") + b":" in code, "missing initializer")
                        # This is an independent instruction-by-instruction decode. No
                        # pre-existing .s or object cache is consulted by the assembler.
                        rebuilt = decoder.assemble(code)
                        require(identity(raw, rebuilt, platform) == raw, "noncanonical input")
                    except Exception as exc:
                        raise ValueError(f"module {i} {row[0]}: {exc}") from exc
                    totals.update(counts)
                    totals.update(objects=1, object_bytes=len(raw), assembly_bytes=len(code))
                    spec["sources"][key] = digest(code)
                    entry(z, key, code)
                    if i == 1 or i % 100 == 0 or i == len(rows):
                        print(platform, i, "/", len(rows), "objects identical,",
                              totals["instructions"], "instructions", flush=True)
                entry(z, "ASSEMBLY.json", canonical(spec))
            check_archive(path)
            path.rename(out)
    finally:
        decoder.close()
    print(canonical(spec["recovery"]).decode().strip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(required=True)
    one = modes.add_parser("object", help="single .o to a new directory, checked using clang -cc1as")
    one.set_defaults(action=single)
    one.add_argument("--clang-dir", type=Path, help="default: directory of the LLVM shared library")
    all_objects = modes.add_parser("native", help="full Native directory to an assembly-only ZIP")
    all_objects.set_defaults(action=pack)
    for mode in (one, all_objects):
        mode.add_argument("input", type=Path)
        mode.add_argument("--llvm", required=True, type=Path, help="LLVM 23 shared library file")
        mode.add_argument("--out", required=True, type=Path)
        mode.add_argument("--sha256", help="optional expected input .o or NATIVE.json digest")
        mode.add_argument("--reserve-mib", type=int, default=4096)
    args = parser.parse_args()
    path, llvm = (p.resolve(strict=True) for p in (args.input, args.llvm))
    out = args.out.resolve()
    require(llvm.is_file() and not out.exists() and not out.is_relative_to(llvm.parent),
            "use a new output separate from LLVM")
    require(0 <= args.reserve_mib <= 1048576, "invalid memory limit")
    if args.sha256:
        require(hash_path(path if args.action == single else path / "NATIVE.json") == args.sha256,
                "unexpected input digest")
    wait_memory(args.reserve_mib)
    out.parent.mkdir(parents=True, exist_ok=True)
    args.action(args, path, out, llvm)


if __name__ == "__main__":
    main()
