#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Pack just module assembly and data, or recover the exact indexed native library."""
import argparse
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import csv
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time
import zipfile

from assembly_export import AS_FLAGS, TRIPLE, canonical, digest, entry, normalize, require
from native_archive import FIELDS, PROGRAMS, dependencies, hash_path, write_member
from verify_native import verify

COUNTS = {"sdk": 2890, "packages": 427, "mathlib": 8803}
if os.name == "nt":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "windows"))
    from rebuild_sdk import wait_memory
else:
    def wait_memory(_limit):
        pass


class ModuleArchive(zipfile.ZipFile):
    """Serialize whole member lifetimes on free-threaded Python, including close."""
    def __init__(self, path):
        super().__init__(path, "r")
        self.read_lock = threading.Lock()

    def read(self, *args, **kwargs):
        with self.read_lock:
            return super().read(*args, **kwargs)


def source(name):
    require(re.fullmatch(r"[\w']+(\.[\w']+)*", name), "invalid module name")
    return "src/" + name.replace(".", "/") + ".s"


def notice(key):
    require(re.fullmatch(r"LICENSES/(sdk|packages|mathlib)/[\w-]+/LICENSES?(?:\.txt)?", key),
            "invalid license path: " + key)
    require(not re.fullmatch(r"CON|PRN|AUX|NUL|(?:COM|LPT)[0-9¹²³]", key.split("/")[2], re.I),
            "reserved license folder")
    return key


def rows_for(meta, blob):
    platform = meta["platform"]
    require(meta["schema"] == 1 and platform in TRIPLE and meta["target"] == TRIPLE[platform]
            and digest(blob) == meta["modules_sha256"], "bad native library metadata")
    table = blob.decode("utf-8").splitlines()
    require(table and table[0].split("\t") == FIELDS, "bad module table header")
    rows = [line.split("\t") for line in table[1:]]
    names, programs, members = set(), {}, 0
    counts = {kind: {} for kind in COUNTS}
    for row in rows:
        require(len(row) == len(FIELDS), "invalid module entry")
        mod, kind, pkg, output, init, h, imports = row
        path = source(mod).casefold()
        require(path not in names and kind in counts and re.fullmatch(r"[\w-]+", pkg)
                and re.fullmatch(r"initialize_\w+", init) and re.fullmatch(r"[a-f0-9]{64}", h)
                and " ".join(sorted(set(imports.split()))) == imports, "invalid module: " + mod)
        names.add(path)
        counts[kind][pkg] = counts[kind].get(pkg, 0) + 1
        if mod in PROGRAMS:
            require(kind == "sdk" and output == "programs/" + mod + ".o", "wrong driver path")
            programs[output] = h
        else:
            require(output == f"m{members:06}.o", "wrong member order")
            members += 1
    require({k: sum(v.values()) for k, v in counts.items()} == COUNTS and counts == meta["counts"]
            and programs == meta["programs"] and len(programs) == len(PROGRAMS)
            and members == meta["members"], "inconsistent module totals")
    modules = {r[0] for r in rows}
    require(dependencies(rows, modules) == modules, "incomplete module graph")
    closure = {k: len(dependencies(rows, [k])) for k in ("Init", "Std", "Lean", "Lake", "Mathlib")
               if k in modules}
    require(meta["closure"] == closure and re.fullmatch(r"[a-f0-9]{64}", meta["archive_sha256"]),
            "invalid archive digest or dependency counts")
    return rows


def catalog(z):
    """Check every name before any tool execution or file creation."""
    spec = json.loads(z.read("ASSEMBLY.json"))
    native, table = z.read("NATIVE.json"), z.read("MODULES.tsv")
    meta = json.loads(native)
    require(spec["schema"] == 1 and spec["native"] == digest(native)
            and spec["assembler"] == AS_FLAGS, "unexpected assembly build")
    rows = rows_for(meta, table)
    keys = {source(r[0]) for r in rows}
    require(set(spec["sources"]) == keys, "assembly inventory mismatch")
    licenses = {notice(n) for n in spec["licenses"]}
    require(len(licenses) == len({s.casefold() for s in licenses}) and
            all(any(p.startswith("LICENSES/" + k + "/") for p in licenses) for k in COUNTS),
            "missing license group or duplicate notice")
    keys.update(licenses | {"ASSEMBLY.json", "NATIVE.json", "MODULES.tsv"})
    require(set(z.namelist()) == keys and len(z.namelist()) == len(keys),
            "extra, missing or duplicate archive entry")
    for k in licenses:
        require(digest(z.read(k)) == spec["licenses"][k], "notice changed: " + k)
    return meta, rows, spec


def checked_source(z, spec, row):
    key = source(row[0])
    data = z.read(key)
    require(digest(data) == spec["sources"][key] and b".intel_syntax" in data
            and b"\n" + row[4].encode("ascii") + b":" in data, "changed assembly: " + key)
    return data


def check_archive(path):
    total = 0
    with zipfile.ZipFile(path) as z:
        meta, rows, spec = catalog(z)
        for row in rows:
            total += len(checked_source(z, spec, row))
    print(meta["target"], len(rows), "assembly files,", total, "bytes,", hash_path(path), flush=True)


def pack(args):
    native = args.native.resolve(strict=True)
    out = args.out.resolve()
    require(not out.exists() and not out.is_relative_to(native), "use a new separate ZIP")
    meta, rows = verify(native)
    table = (native / "MODULES.tsv").read_bytes()
    require(rows_for(meta, table) == rows, "changed native metadata")
    raw = (native / "NATIVE.json").read_bytes()
    require(json.loads(raw) == meta, "changed library metadata")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        path = Path(temp) / "assembly.zip"
        spec = dict(schema=1, native=digest(raw), assembler=AS_FLAGS, sources={}, licenses={})
        with zipfile.ZipFile(path, "x") as z:
            entry(z, "NATIVE.json", raw)
            entry(z, "MODULES.tsv", table)
            for file in sorted((native / "LICENSES").rglob("*")):
                if file.is_file():
                    require(file.resolve().is_relative_to(native), "external license")
                    name = notice(file.relative_to(native).as_posix())
                    contents = file.read_bytes()
                    spec["licenses"][name] = digest(contents)
                    entry(z, name, contents)
            for kind in COUNTS:
                with zipfile.ZipFile(getattr(args, kind)) as src:
                    index = src.read("INDEX.tsv")
                    build = json.loads(src.read("BUILD.json"))
                    config = build["configuration"]
                    require(build["kind"] == kind and build["platform"] == meta["platform"]
                            and build["counts"] == meta["counts"][kind] and config["target"] == meta["target"]
                            and config["headers"] == meta["headers"] and config["assembler"] == AS_FLAGS
                            and digest(index) == build["index_sha256"], "wrong export: " + kind)
                    refs = list(csv.DictReader(io.StringIO(index.decode("utf-8")), delimiter="\t"))
                    subset = [row for row in rows if row[1] == kind]
                    require(len(refs) == len(subset) == COUNTS[kind], "wrong export size")
                    expected = {source(row[0])[4:] for row in subset}
                    names = src.namelist()
                    require(len(names) == len(set(names)) and {p for p in names if p.endswith(".s")} == expected,
                            "unexpected assembly sources")
                    for row, ref in zip(subset, refs):
                        mod, _, pkg, _, init, h, _ = row
                        require(mod == ref["module"] and pkg == ref["package"] and init == ref["initializer"]
                                and h == ref["direct_sha256"] == ref["object_sha256"], "wrong object: " + mod)
                        key = source(mod)
                        code = src.read(key[4:])
                        require(len(code) == int(ref["assembly_bytes"]) and digest(code) == ref["assembly_sha256"],
                                "wrong assembly: " + mod)
                        spec["sources"][key] = ref["assembly_sha256"]
                        entry(z, key, code)
                        if len(spec["sources"]) % 500 == 0:
                            print("Packed", len(spec["sources"]), flush=True)
            entry(z, "ASSEMBLY.json", canonical(spec))
        check_archive(path)
        path.rename(out)


def run(ctx, cwd, program, args, data=b""):
    tools, reserve = ctx
    command = tools / (program + (".exe" if os.name == "nt" else ""))
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC") if k in os.environ}
    system = str(Path(env["SystemRoot"]) / "System32") if os.name == "nt" else os.defpath
    env.update(PATH=str(tools)+os.pathsep+system, HOME=str(cwd), LC_ALL="C",
               TEMP=str(cwd), TMP=str(cwd), TMPDIR=str(cwd))
    flags = subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    for attempt in range(3):
        wait_memory(reserve)
        try:
            proc = subprocess.run([command, *args], input=data, capture_output=True, cwd=cwd,
                                  timeout=3600, env=env, creationflags=flags)
        except OSError as e:
            if attempt == 2 or getattr(e, "winerror", None) not in (8, 14, 1455):
                raise
        else:
            if proc.returncode == 0:
                return proc.stdout
            if attempt == 2 or os.name != "nt" or proc.returncode not in (0xC0000017, 0xC000012D, 0xC0000142):
                raise RuntimeError(f"{program} exit {proc.returncode}: {proc.stderr[:300]!r}")
        time.sleep(6)


def cached_object(item, checksum, module):
    """A newly renamed file can still have a Windows sharing lock for a moment."""
    for attempt in range(7):
        try:
            require(not item.is_symlink(), "external cache entry")
            data = item.read_bytes()
        except FileNotFoundError:
            return None
        except PermissionError:
            if os.name != "nt" or attempt == 6:
                raise
            time.sleep(0.05 * (2 ** attempt))
        else:
            require(digest(data) == checksum, "damaged object cache: " + module)
            return data


def cache_object(item, data, checksum, module):
    """Publish complete objects. Another producer may have finished the same unit."""
    require(digest(data) == checksum, "unverified object: " + module)
    with tempfile.TemporaryDirectory(dir=item.parent) as td:
        part = Path(td) / "ready"
        part.write_bytes(data)
        for attempt in range(7):
            if cached_object(item, checksum, module) is not None:
                return
            try:
                if os.name == "nt":
                    part.rename(item)  # Does not replace an existing file on Windows.
                else:
                    os.link(part, item)
                return
            except FileExistsError:
                if attempt == 6:
                    raise
            except PermissionError:
                if os.name != "nt" or attempt == 6:
                    raise
                time.sleep(0.05 * (2 ** attempt))


def assemble(z, spec, meta, row, ctx, tmp, cache, cache_only=False):
    code = checked_source(z, spec, row)
    checksum = row[5]
    if cache is not None:
        folder = cache / checksum[:2]
        require(folder.resolve().is_relative_to(cache), "external cache path")
        folder.mkdir(exist_ok=True)
        item = folder / (checksum + ".o")
        data = cached_object(item, checksum, row[0])
        if data is not None:
            return data, True
    require(not cache_only, "missing verified object: " + row[0])
    # Standard streams also work for long module names on Windows. Each
    # invocation assembles a single unit, preserving its local symbol scope.
    raw = run(ctx, tmp, "clang", ["-cc1as", "-triple", meta["target"], *AS_FLAGS, "-", "-o", "-"], code)
    data = normalize(raw, meta["platform"])
    require(digest(data) == checksum, "reassembled object differs: " + row[0])
    if cache is not None:
        cache_object(item, data, checksum, row[0])
    return data, False


def ordered(rows, jobs, function):
    """At most two units per worker in flight, with deterministic output order."""
    with ThreadPoolExecutor(jobs) as pool:
        queue = deque()
        for row in rows:
            queue.append(pool.submit(function, row))
            if len(queue) >= 2 * jobs:
                yield queue.popleft().result()
        while queue:
            yield queue.popleft().result()


def restore(args):
    tools = args.clang_dir.resolve(strict=True)
    ctx = tools, args.reserve_mib
    require(1 <= args.jobs <= 16 and 0 <= args.reserve_mib <= 1048576, "bad resource limits")
    path = args.archive.resolve(strict=True)
    out = args.out.resolve()
    cache = args.cache.resolve() if args.cache else None
    require(not out.exists() and not out.is_relative_to(tools.parent), "use a new separate output")
    if cache is not None:
        require(not (cache.is_relative_to(tools.parent) or out.is_relative_to(cache)
                     or cache.is_relative_to(out) or path.is_relative_to(cache)), "use a separate cache")
    with ModuleArchive(path) as z:
        meta, rows, spec = catalog(z)
        if args.module:
            rows = [r for r in rows if r[0] == args.module]
            require(len(rows) == 1, "unknown module")
        out.parent.mkdir(parents=True, exist_ok=True)
        if cache is not None:
            cache.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out.parent) as td:
            tmp = Path(td)
            dst = tmp / "result"
            dst.mkdir()

            def build(row):
                return assemble(z, spec, meta, row, ctx, tmp, cache, args.cache_only)

            if args.module:
                obj, hit = build(rows[0])
                (dst / "code.s").write_bytes(checked_source(z, spec, rows[0]))
                (dst / "code.o").write_bytes(obj)
                dis = run(ctx, dst, "llvm-objdump", ["-dr", "--x86-asm-syntax=intel", "code.o"])
                require(b"<"+rows[0][4].encode()+b">:" in dis, "missing initializer")
                (dst / "code.disasm.txt").write_bytes(dis)
                (dst / "MODULE.txt").write_text(args.module+"\n", encoding="utf-8")
                print(args.module, digest(obj), "cache" if hit else "assembled", flush=True)
            else:
                (dst / "programs").mkdir()
                for key in ("NATIVE.json", "MODULES.tsv", *sorted(spec["licenses"])):
                    dest = dst / key
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(z.read(key))
                cached = 0
                with (dst / "libLeanAsm.a").open("xb") as f:
                    f.write(b"!<arch>\n")
                    for i, (row, (obj, hit)) in enumerate(zip(rows, ordered(rows, args.jobs, build)), 1):
                        cached += int(hit)
                        if row[0] in PROGRAMS:
                            (dst / row[3]).write_bytes(obj)
                        else:
                            write_member(f, row[3], obj)
                        if i == 1 or i % 250 == 0:
                            print(meta["platform"], i, "/", len(rows), "cached", cached, flush=True)
                run(ctx, dst, "llvm-ar", ["--format=gnu", "sD", "libLeanAsm.a"])
                require(verify(dst, meta["platform"]) == (meta, rows), "changed library metadata")
                print("Verified", len(rows), "units,", cached, "cached,", meta["archive_sha256"], flush=True)
            dst.rename(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="action", required=True)
    create = modes.add_parser("pack", help="extract assembly and metadata from checked exports")
    for key in ("native", *COUNTS, "out"):
        create.add_argument("--" + key, type=Path, required=True)
    check = modes.add_parser("check")
    restore_cmd = modes.add_parser("restore")
    for p in (check, restore_cmd):
        p.add_argument("archive", type=Path)
        p.add_argument("--sha256", help="expected SHA-256 of the source archive")
    restore_cmd.add_argument("--clang-dir", type=Path, required=True)
    restore_cmd.add_argument("--out", type=Path, required=True)
    restore_cmd.add_argument("--module", help="produce one module's source, object and relocation listing")
    restore_cmd.add_argument("--cache", type=Path, help="optional resumable object cache outside the output")
    restore_cmd.add_argument("--cache-only", action="store_true", help="reject missing objects instead of invoking clang")
    restore_cmd.add_argument("--jobs", type=int, default=2)
    restore_cmd.add_argument("--reserve-mib", type=int, default=4096, help="free Windows memory before launching a tool")
    args = parser.parse_args()
    if args.action == "pack":
        pack(args)
    else:
        if args.sha256:
            require(hash_path(args.archive) == args.sha256, "wrong source archive digest")
        if args.action == "check":
            check_archive(args.archive)
        else:
            restore(args)


if __name__ == "__main__":
    main()
