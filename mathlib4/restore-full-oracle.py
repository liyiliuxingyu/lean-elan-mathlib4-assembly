#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare a published mathlib-ltar --restore tree with pinned leantar archives."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def archive_rows(manifest, corpus):
    for line_no, line in enumerate(manifest.read_text(encoding="utf-8").splitlines(), 1):
        fields = line.split("\t")
        if (len(fields) != 3 or not fields[0]
                or not re.fullmatch(r"[0-9a-f]{16}\.ltar", fields[1])
                or not re.fullmatch(r"[0-9a-f]{64}", fields[2])):
            raise ValueError(f"{manifest}:{line_no}: expected MODULE, ARCHIVE, SHA256")
        module, filename, checksum = fields
        yield module, corpus / filename, checksum


def walk_tree(root):
    """Read relative regular-file and directory paths without following links."""
    files = set()
    directories = set()

    def scan(directory):
        with os.scandir(root / directory) as entries:
            for entry in entries:
                path = directory / entry.name
                if entry.is_dir(follow_symlinks=False):
                    directories.add(path)
                    scan(path)
                elif entry.is_file(follow_symlinks=False):
                    files.add(path)
                else:
                    raise ValueError(f"unexpected non-regular entry: {root / path}")

    scan(Path())
    return files, directories


def compare_paths(label, expected, actual):
    if expected != actual:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise ValueError(f"{label}: missing {len(missing)} {missing[:3]}, "
                         f"extra {len(extra)} {extra[:3]}")


def compare_content(expected, actual):
    digest = hashlib.sha256()
    total = 0
    with expected.open("rb") as ref, actual.open("rb") as got:
        while True:
            chunk = ref.read(1024 * 1024)
            if chunk != got.read(1024 * 1024):
                raise ValueError(f"byte mismatch: {actual} (block at {total})")
            if not chunk:
                return total, digest.digest()
            digest.update(chunk)
            total += len(chunk)


def verify_module(row, reader, leantar, published, olean_only):
    module, archive, checksum = row
    digest = hashlib.sha256()
    with archive.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != checksum:
        raise ValueError(f"{archive}: SHA256 differs from manifest")
    listing = subprocess.check_output([reader, "--list", archive], text=True, encoding="utf-8")
    names = set()
    for line in listing.splitlines():
        encoding, offset, size, name = line.split("\t", 3)
        path = Path(name)
        if (path.is_absolute() or not path.parts or ".." in path.parts or path in names
                or not encoding or not offset.isdecimal() or not size.isdecimal()):
            raise ValueError(f"{archive}: invalid or duplicate listed member: {line}")
        names.add(path)
    # The manifest ties the archive to exactly one compiled Lean module.
    oleans = [path for path in names if path.suffix == ".olean"]
    module_path = "lib/lean/" + module.replace(".", "/") + ".olean"
    if len(oleans) != 1 or not oleans[0].as_posix().endswith("/" + module_path):
        raise ValueError(f"{archive}: expected one compiled module for {module}")

    with tempfile.TemporaryDirectory(prefix="leantar-module-") as work:
        reference = Path(work)
        subprocess.run([leantar, "--jobs", "1", "-f", "-C", reference, "-x", archive],
                       check=True, stdout=subprocess.DEVNULL)
        official, _ = walk_tree(reference)
        compare_paths(f"{module}: reader listing vs leantar", official, names)
        selected = oleans if olean_only else official
        return [(path, *compare_content(reference / path, published / path))
                for path in selected]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reader", type=Path)
    parser.add_argument("leantar", type=Path)
    parser.add_argument("full_corpus", type=Path)
    parser.add_argument("published_root", type=Path)
    parser.add_argument("deps_manifest", nargs="?", type=Path)
    parser.add_argument("deps_corpus", nargs="?", type=Path)
    parser.add_argument("--olean-only", action="store_true",
                        help="verify a tree produced by --restore-olean")
    args = parser.parse_args()
    if bool(args.deps_manifest) != bool(args.deps_corpus):
        parser.error("supply both DEPS_MANIFEST and DEPS_CORPUS")
    manifest = Path(__file__).with_name("catalog-full-corpus.tsv")
    rows = list(archive_rows(manifest, args.full_corpus.resolve()))
    if args.deps_manifest:
        rows.extend(archive_rows(args.deps_manifest, args.deps_corpus.resolve()))
    if not rows or len({row[0] for row in rows}) != len(rows):
        raise ValueError("empty corpus or duplicate module in manifests")

    reader = args.reader.resolve()
    leantar = args.leantar.resolve()
    published = args.published_root
    if published.is_symlink() or not published.is_dir():
        raise ValueError(f"expected a published directory: {published}")
    actual_files, actual_dirs = walk_tree(published)
    records = {}
    with ThreadPoolExecutor(max_workers=min(3, len(rows))) as pool:
        for members in pool.map(
                lambda row: verify_module(row, reader, leantar, published, args.olean_only), rows):
            for path, size, digest in members:
                if path in records:
                    raise ValueError(f"multiple archives supply {path}")
                records[path] = (size, digest)
    compare_paths("published files", records.keys(), actual_files)
    expected_dirs = {p for path in records for p in path.parents if p != Path(".")}
    compare_paths("published directories", expected_dirs, actual_dirs)

    # Hash ordered records: UTF-8 path, NUL, u64le length, raw 32-byte SHA256.
    tree_digest = hashlib.sha256()
    total = 0
    for path in sorted(records, key=lambda p: p.as_posix()):
        size, digest = records[path]
        tree_digest.update(path.as_posix().encode("utf-8") + b"\0")
        tree_digest.update(size.to_bytes(8, "little") + digest)
        total += size
    print(f"archives\t{len(rows)}\nfiles\t{len(records)}\ndirectories\t{len(actual_dirs)}\n"
          f"bytes\t{total}\ntree_sha256\t{tree_digest.hexdigest()}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
