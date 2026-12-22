#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build and audit an indexed static library from trusted module exports."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import zipfile

from assembly_export import INIT, TRIPLE, canonical, digest, normalize, require

# Separate executable entry points. Each of these has its own main.
PROGRAMS = {"LakeMain", "Leanc", "LeanChecker", "LeanExport", "LeanIR"}
IMPORT = re.compile(rb"^lean_object\* (initialize_\w+)\(uint8_t builtin\);[ \t\r]*$", re.M)
MAIN = re.compile(rb"^int main\(", re.M)
FIELDS = ["module", "kind", "package", "member", "initializer", "object_sha256", "imports"]


def hash_path(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for data in iter(lambda: f.read(1048576), b""):
            h.update(data)
    return h.hexdigest()


def write_member(stream, name, data):
    require(len(name) <= 15 and len(data) < 10**10, "GNU short member limit")
    header = f"{name+'/':<16}{0:<12}{0:<6}{0:<6}{'644':<8}{len(data):<10}\x60\n"
    require(len(header) == 60, "invalid ar header size")
    stream.write(header.encode("ascii"))
    stream.write(data)
    if len(data) % 2:
        stream.write(b"\n")


def symbol_table(data, width, members):
    """Read the GNU / or /SYM64/ index, including the member header offsets."""
    require(len(data) >= width, "short symbol index")
    count = int.from_bytes(data[:width], "big")
    start = (count + 1) * width
    require(count >= len(members) and start < len(data), "invalid GNU symbol count")
    offsets = struct.iter_unpack(">I" if width == 4 else ">Q", memoryview(data)[width:start])
    indexed = set()
    initializers = {}
    for (offset,) in offsets:
        end = data.find(b"\0", start)
        require(end > start, "empty or truncated symbol")
        indexed.add(offset)
        if data.startswith(b"initialize_", start):
            name = data[start:end].decode("ascii")
            require(name not in initializers, "duplicate initializer " + name)
            initializers[name] = offset
        start = end + 1
    require(data[start:] in (b"", b"\0"), "unexpected symbol data")
    return indexed, initializers


def audit_archive(stream, members, expected=None, *, unindexed=()):
    """Check all member bytes and every index offset, including known empty objects."""
    empty = set(unindexed)
    require(empty <= members.keys() and (not empty or expected is None) and len(empty) < len(members),
            "invalid unindexed member list")
    exported = members.keys() - empty
    require(stream.read(8) == b"!<arch>\n", "not an embedded GNU archive")
    seen = {}
    indexed = None
    while header := stream.read(60):
        offset = stream.tell() - 60
        require(len(header) == 60 and header[58:] == b"\x60\n", "invalid ar header")
        size = header[48:58].strip()
        require(size.isdigit(), "bad ar member length")
        size = int(size)
        raw = header[:16].rstrip()
        if raw in (b"/", b"/SYM64/"):
            require(indexed is None and not seen and 0 < size <= 512 * 1024**2,
                    "unexpected symbol table")
            data = stream.read(size)
            require(len(data) == size, "truncated symbol table")
            indexed, inits = symbol_table(data, 4 if raw == b"/" else 8, exported)
            del data
        else:
            require(raw.endswith(b"/"), "unexpected member name")
            name = raw[:-1].decode("ascii")
            require(name in members and name not in seen, "unexpected or duplicate member " + name)
            seen[name] = offset
            h = hashlib.sha256()
            left = size
            while left:
                chunk = stream.read(min(1048576, left))
                require(chunk, "truncated ar member")
                h.update(chunk)
                left -= len(chunk)
            require(h.hexdigest() == members[name], "member mismatch " + name)
        if size % 2:
            require(stream.read(1) == b"\n", "bad ar padding")
    require(seen.keys() == members.keys() and indexed == {seen[name] for name in exported},
            "missing member, symbol table or invalid index offset")
    if expected is not None:
        require(inits == {symbol: seen[member] for member, symbol in expected.items()},
                "initializer points to the wrong member")


def load_bundle(archive, kind, target, headers, dst, entries, members, stream):
    with zipfile.ZipFile(archive) as bundle:
        require(len(bundle.namelist()) == len(set(bundle.namelist())), "duplicate archive entries")
        build = json.loads(bundle.read("BUILD.json"))
        cfg = build["configuration"]
        require(build["kind"] == kind and build["platform"] == target and cfg["target"] == TRIPLE[target],
                "wrong platform or collection")
        require(headers is None or cfg["headers"] == headers, "different SDK headers")
        table = bundle.read("INDEX.tsv")
        require(digest(table) == build["index_sha256"], "damaged index")
        rows = csv.DictReader(io.StringIO(table.decode("utf-8")), delimiter="\t")
        counts = Counter()
        expected = set()
        for row in rows:
            mod, pkg, init = row["module"], row["package"], row["initializer"]
            require(re.fullmatch(r"[\w']+(\.[\w']+)*", mod) and mod not in entries, "invalid module " + mod)
            require(re.fullmatch(r"[\w.-]+", pkg) and re.fullmatch(r"initialize_\w+", init),
                    "bad module fields")
            key = mod.replace(".", "/")
            expected.add(key + ".o")
            c = bundle.read(key + ".c")
            require(digest(c) == row["c_sha256"] and INIT.findall(c) == [init.encode()],
                    "incorrect generated C for " + mod)
            data = bundle.read(key + ".o")
            h = digest(data)
            require(normalize(data, target) == data and len(data) == int(row["object_bytes"]) and
                    h == row["direct_sha256"] == row["object_sha256"], "invalid object " + mod)
            program = kind == "sdk" and mod in PROGRAMS
            require(bool(MAIN.search(c)) == program, "unexpected entry point for " + mod)
            if program:
                member = "programs/" + mod + ".o"
                if dst is not None:
                    with (dst/member).open("xb") as f:
                        f.write(data)
            else:
                member = f"m{len(members):06}.o"
                members[member] = h
                if stream is not None:
                    write_member(stream, member, data)
            deps = sorted(set(x.decode() for x in IMPORT.findall(c)))
            entries[mod] = [mod, kind, pkg, member, init, h, " ".join(deps)]
            counts[pkg] += 1
        require({p for p in bundle.namelist() if p.endswith(".o")} == expected and
                counts and dict(counts) == build["counts"], "object inventory differs")
        for path in bundle.namelist():
            if dst is not None and path.startswith("LICENSES/") and not path.endswith("/"):
                name = path[len("LICENSES/"):]
                require(re.fullmatch(r"[\w.-]+(/[\w.-]+)*", name) and
                        not {".", ".."}.intersection(name.split("/")), "invalid license name")
                file = dst / "LICENSES" / kind / name
                file.parent.mkdir(parents=True, exist_ok=True)
                with file.open("xb") as output:
                    output.write(bundle.read(path))
        return cfg["headers"], dict(counts)


def dependencies(rows, roots):
    roots = list(roots)
    by_name = {r[0]: r for r in rows}
    by_init = {r[4]: r for r in rows}
    require(len(by_name) == len(by_init) == len(rows), "ambiguous initializer or module")
    missing = set(roots) - by_name.keys()
    require(not missing, f"missing roots: {sorted(missing)[:4]}")
    todo = [by_name[key][4] for key in roots]
    result = set()
    while todo:
        name = todo.pop()
        require(name in by_init, "missing import " + name)
        if name not in result:
            result.add(name)
            todo.extend(by_init[name][6].split())
    return {by_init[init][0] for init in result}


def generate(args):
    dst = args.out.resolve()
    require(not dst.exists(), "choose a new output directory")
    tools = args.clang_dir.resolve(strict=True)
    ar = tools / ("llvm-ar.exe" if os.name == "nt" else "llvm-ar")
    require(ar.is_file() and not dst.is_relative_to(tools), "invalid tool directory or output")
    dst.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as scratch:
        package = Path(scratch) / "native"
        package.mkdir()
        (package / "programs").mkdir()
        headers = None
        counts, entries, members = {}, {}, {}
        library = package / "libLeanAsm.a"
        with library.open("xb") as stream:
            stream.write(b"!<arch>\n")
            for kind in ("sdk", "packages", "mathlib"):
                path = getattr(args, kind)
                if path:
                    headers, counts[kind] = load_bundle(path, kind, args.platform, headers, package,
                                                        entries, members, stream)
                    print(kind, sum(counts[kind].values()), "modules", flush=True)
        require(members, "a module library cannot be empty")
        rows = list(entries.values())
        require(dependencies(rows, entries) == entries.keys(), "incomplete import graph")
        table = package / "MODULES.tsv"
        with table.open("x", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, delimiter="\t", lineterminator="\n")
            writer.writerow(FIELDS)
            writer.writerows(rows)
        env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC") if k in os.environ}
        system = str(Path(os.environ["SystemRoot"])/"System32") if os.name == "nt" else os.defpath
        env.update(PATH=str(tools)+os.pathsep+system, TEMP=scratch, TMP=scratch, TMPDIR=scratch,
                   HOME=scratch, LC_ALL="C")
        subprocess.run([ar, "--format=gnu", "sD", library.name],
                       check=True, cwd=package, env=env, stdin=subprocess.DEVNULL, timeout=1800)
        with library.open("rb") as f:
            audit_archive(f, members, {r[3]: r[4] for r in rows if r[3] in members})
        programs = {r[3]: r[5] for r in rows if r[0] in PROGRAMS}
        for name, h in programs.items():
            require(hash_path(package/name) == h, "entry object changed")
        roots = {k: len(dependencies(rows, [k])) for k in ("Init", "Std", "Lean", "Lake", "Mathlib")
                 if k in entries}
        summary = dict(schema=1, platform=args.platform, target=TRIPLE[args.platform], counts=counts,
                       members=len(members), programs=programs, modules_sha256=hash_path(table),
                       archive_sha256=hash_path(library), headers=headers, closure=roots)
        (package / "NATIVE.json").write_bytes(canonical(summary))
        package.rename(dst)
        print("Verified", len(members), "library objects,", len(programs), "programs,", roots)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sdk", type=Path, required=True)
    ap.add_argument("--packages", type=Path)
    ap.add_argument("--mathlib", type=Path)
    ap.add_argument("--platform", choices=tuple(TRIPLE), required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--clang-dir", type=Path, required=True)
    generate(ap.parse_args())
