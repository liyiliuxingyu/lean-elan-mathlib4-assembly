#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check direct imports against official Lean on an already restored cache."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import subprocess
import sys

bin_dir, stock, corpus, restored = (Path(arg).resolve() for arg in sys.argv[1:])
sources = Path(__file__).resolve().parent
search = [restored / ".lake/build/lib/lean"]
search.extend(sorted(restored.glob(".lake/packages/*/.lake/build/lib/lean")))


def verify(row):
    module, archive, expected_sha = row
    archive = corpus / archive
    if hashlib.sha256(archive.read_bytes()).hexdigest() != expected_sha:
        raise ValueError(f"{module}: wrong archive SHA-256")
    rel = Path(*module.split(".")).with_suffix(".olean")
    paths = [root / rel for root in search if (root / rel).is_file()]
    if len(paths) != 1:
        raise ValueError(f"{module}: expected one restored file, found {paths}")
    ref = subprocess.check_output([stock, paths[0]])
    for cmd, file in [("mathlib-olean", paths[0]), ("mathlib-ltar", archive)]:
        if subprocess.check_output([bin_dir / cmd, "--imports", file]) != ref:
            raise ValueError(f"{module}: {cmd} differs from Lean")
    return module, ref


rows = []
for name in ["catalog-full-corpus.tsv", "cache-dependencies.tsv"]:
    rows.extend(line.split("\t") for line in (sources / name).read_text().splitlines())
rows.sort()
digest = hashlib.sha256()
kinds = {b"import": 0, b"runtime-only": 0}
module_count = 0
with ThreadPoolExecutor(max_workers=4) as pool:
    for module, listing in pool.map(verify, rows):
        # Include each module, even if it has no imports. Paths exclude NUL.
        digest.update(module.encode() + b"\0" + listing + b"\0")
        module_count += 1
        for line in listing.splitlines():
            kind, path = line.split(b"\t")
            if not path.endswith(b".olean"):
                raise ValueError(f"{module}: invalid path {path!r}")
            kinds[kind] += 1
expected_digest = "5e8dff21eee058a1db8f2d711afaed31f06754edcc71a65b5196c7e521848660"
if (module_count, kinds[b"import"], kinds[b"runtime-only"], digest.hexdigest()) != (
        6641, 33342, 0, expected_digest):
    raise ValueError("ordered direct import listings differ from the v4.19.0 reference")
print(f"modules\t{module_count}\nimports\t{kinds[b'import']}\nruntime-only\t{kinds[b'runtime-only']}"
      f"\nsha256\t{digest.hexdigest()}")
