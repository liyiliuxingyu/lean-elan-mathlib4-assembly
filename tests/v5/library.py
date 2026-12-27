#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check a copied v5 corpus with imports using only the two assembly programs."""
import argparse
from collections import Counter
import os
from pathlib import Path
import subprocess
import tempfile

from corpus import groups, run
from proof_corpus import INIT, TAGS, reconcile, write


def baseline(path):
    required = set()
    if path:
        with path.open(encoding="utf-8") as src:
            if next(src).rstrip("\n") != "context\tlibrary\tmodule\tname\tresult":
                raise ValueError("expected a PROOFS.tsv header")
            for line in src:
                mode, lib, mod, key, status = line.rstrip("\n").split("\t")
                if mode not in ("library", "single", "imports") or status not in TAGS:
                    raise ValueError((mode, status))
                if status == "checked":
                    required.add((lib, mod, key))
        if not required:
            raise ValueError("no baseline successes to compare")
    return required


def batches(reader, chunks, output, code, required):
    counts = Counter()
    rows = (line.removesuffix(b"\n").decode("utf-8") for line in output)
    offset = 0
    for items in chunks:
        paths = [p for _, _, p in items]
        raw = run(reader, ["--batch-list"], paths)
        declarations = iter(raw.decode("utf-8").splitlines())

        def checked():
            for entry in reconcile(items, declarations, rows, offset):
                lib, mod, names, stats = entry
                counts.update(stats)
                for name, status in names:
                    if status == "checked":
                        required.discard((lib, mod, name))
                yield entry

        yield "library", checked()
        offset += len(items)
    want = 0 if counts["checked"] and not (counts["unsupported"] or counts["rejected"]) else 1
    if next(rows, None) is not None or code != want:
        raise ValueError(("trailing rows or unexpected exit code", code, want))
    if required:
        raise ValueError(("previously checked names lost", len(required), sorted(required)[:10]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("checker", "reader", "out"):
        parser.add_argument("--"+field, type=Path, required=True)
    parser.add_argument("--toolchain", type=Path)
    parser.add_argument("--mathlib", type=Path)
    parser.add_argument("--init-only", type=Path, metavar="LIB", help="just the six Init fixtures")
    parser.add_argument("--require", type=Path, metavar="PROOFS.tsv",
                        help="require every success in the previous report")
    parser.add_argument("--check", type=Path, metavar="LIBRARY_RESULTS.tsv",
                        help="compare module counts and all ordered theorem results")
    args = parser.parse_args()
    checker, reader = args.checker.resolve(strict=True), args.reader.resolve(strict=True)
    if args.init_only and not (args.toolchain or args.mathlib):
        lib = args.init_only.resolve(strict=True)
        roots, paths = [lib], [lib]
        chunks = [[("LeanSDK", "Init."+s, lib/"Init"/(s+".olean")) for s in INIT]]
    elif not args.init_only and args.toolchain and args.mathlib:
        tc, ml = args.toolchain.resolve(strict=True), args.mathlib.resolve(strict=True)
        roots = [tc, ml]
        paths = [tc/"lib/lean", ml/".lake/build/lib/lean",
                 *sorted((ml/".lake/packages").glob("*/.lake/build/lib/lean"))]
        chunks = list(groups(tc, ml))
    else:
        parser.error("specify --toolchain and --mathlib, or --init-only")
    if any(args.out.resolve().is_relative_to(d) for d in roots):
        parser.error("write outside the input copies")
    if any(os.pathsep in str(p) for p in paths):
        parser.error("input path contains the LEAN_PATH separator")
    required = baseline(args.require)
    names = [mod for items in chunks for _, mod, _ in items]
    if not names or len({os.path.normcase(m) for m in names}) != len(names):
        raise ValueError("empty or ambiguous module list")
    request = b"".join(m.encode("utf-8")+b"\0" for m in names)
    env = dict(os.environ, LEAN_PATH=os.pathsep.join(map(str, paths)), PATH="")
    args.out.mkdir(parents=True, exist_ok=False)
    print("Checking", len(names), "roots and preserving", len(required), "earlier successes", flush=True)
    # Keep RAM for the mapped modules. Only one metadata batch and one
    # module's proof results need to be resident during reconciliation.
    with tempfile.TemporaryFile(dir=args.out) as output:
        p = subprocess.run([checker, "--library", "--lean-path"], input=request,
                           env=env, stdout=output, stderr=subprocess.PIPE, timeout=7200)
        if p.returncode not in (0, 1) or p.stderr:
            raise RuntimeError((p.returncode, p.stderr[:200]))
        output.seek(0)
        write(args.out, batches(reader, chunks, output, p.returncode, required))
    if args.check:
        report = (args.out/"PROOF_RESULTS.tsv").read_text(encoding="utf-8")
        if report != args.check.read_text(encoding="utf-8"):
            raise ValueError(("summary or result digest differs", str(args.check)))


if __name__ == "__main__":
    main()
