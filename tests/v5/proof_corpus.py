#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Recheck every stored v5 theorem, initially in its own module only."""
import argparse
from collections import Counter, defaultdict
import hashlib
import os
from pathlib import Path
import subprocess

from corpus import groups, row, run

TAGS = ("checked", "unsupported", "rejected")
INIT = ("Prelude", "Coe", "Notation", "SizeOf", "Tactics", "Core")


def reports(checker, reader, items, env, contextual=False):
    paths = [path for _, _, path in items]
    declarations = iter(run(reader, ["--batch-list"], paths).decode("utf-8").splitlines())
    if contextual:
        if len(items) != 1:
            raise ValueError("one root at a time with imports")
        command, data = [checker, paths[0], "--all", "--lean-path"], b""
    else:
        command = [checker, "--batch"]
        data = b"".join(str(f).encode("utf-8")+b"\0" for f in paths)
    p = subprocess.run(command, input=data, env=env, capture_output=True, timeout=1800)
    if p.returncode not in (0, 1) or p.stderr:
        raise RuntimeError((paths[0], p.returncode, p.stderr[:240]))
    result = iter(p.stdout.decode("utf-8").splitlines())
    batch = Counter()
    for item in reconcile(items, declarations, result):
        batch.update(item[3])
        yield item
    want = 0 if batch["checked"] and not (batch["unsupported"] or batch["rejected"]) else 1
    if next(result, None) is not None or p.returncode != want:
        raise ValueError(("unexpected trailing output or status", p.returncode, want))


def reconcile(items, declarations, result, offset=None):
    """Match each reported proof with the independent declaration stream."""
    for lib, mod, _ in items:
        if offset is not None:
            expected = row("unit", offset, mod.replace(".", "/")+".olean").rstrip("\n")
            if next(result) != expected:
                raise ValueError((mod, "incorrect unit header"))
            offset += 1
        stats = Counter()
        names = []
        for declaration in declarations:
            fields = declaration.split("\t")
            if fields[0] == "module":
                if len(fields) != 12 or int(fields[6]) != len(names):
                    raise ValueError((mod, "incorrect declaration tally"))
                break
            if fields[0] != "stored-theorem":
                continue
            state, key = next(result).split("\t")
            if key != fields[1] or state not in TAGS:
                raise ValueError((mod, fields, key, state))
            names.append((key, state))
            stats[state] += 1
        else:
            raise ValueError((mod, "missing declarations"))
        expected = row("module", len(names), *(stats[k] for k in TAGS)).rstrip("\n")
        if next(result) != expected:
            raise ValueError((mod, "mismatched proof outcomes"))
        yield lib, mod, names, stats
    if next(declarations, None) is not None:
        raise ValueError("extra module from the metadata reader")


def write(folder, batches):
    folder.mkdir(exist_ok=True, parents=True)
    tally, digests = defaultdict(Counter), defaultdict(dict)
    with (folder/"PROOFS.tsv").open("x", encoding="utf-8", newline="") as out, \
         (folder/"COVERAGE.tsv").open("x", encoding="utf-8", newline="") as coverage:
        out.write(row("context", "library", "module", "name", "result"))
        coverage.write(row("context", "library", "module", "theorems", *TAGS))
        n = 0
        for mode, entries in batches:
            for lib, mod, names, stats in entries:
                key = mode, lib
                if mod in digests[key]:
                    raise ValueError(("duplicate", key, mod))
                h = hashlib.sha256()
                for name, state in names:
                    line = row(*key, mod, name, state)
                    h.update(line.encode("utf-8"))
                    out.write(line)
                digests[key][mod] = h.digest()
                tally[key].update(stats)
                coverage.write(row(*key, mod, len(names), *(stats[k] for k in TAGS)))
                n += 1
            print(n, mode, lib, mod, flush=True)
    with (folder/"PROOF_RESULTS.tsv").open("x", encoding="utf-8", newline="") as report:
        report.write(row("context", "library", "modules", "theorems", *TAGS, "sha256"))
        for key, values in sorted(tally.items()):
            h = hashlib.sha256()
            for mod, digest in sorted(digests[key].items()):
                h.update(mod.encode("utf-8")+b"\0"+digest)
            result = row(*key, len(digests[key]), sum(values.values()), *(values[k] for k in TAGS),
                         h.hexdigest())
            report.write(result)
            print(result, end="", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ("checker", "reader", "out"):
        ap.add_argument("--"+key, type=Path, required=True)
    ap.add_argument("--toolchain", type=Path)
    ap.add_argument("--mathlib", type=Path)
    ap.add_argument("--init-only", type=Path, metavar="LIB", help="only the six Init modules beneath LIB")
    args = ap.parse_args()
    if args.init_only and (args.toolchain or args.mathlib):
        ap.error("--init-only takes the place of --toolchain and --mathlib")
    if not args.init_only and not (args.toolchain and args.mathlib):
        ap.error("provide --toolchain and --mathlib, or --init-only")
    env = dict(os.environ)
    env.pop("LEAN_PATH", None)
    if args.init_only:
        lib = args.init_only.resolve(strict=True)
        roots = (lib,)
    else:
        tc, ml = args.toolchain.resolve(strict=True), args.mathlib.resolve(strict=True)
        lib = tc/"lib/lean"
        roots = (tc, ml)
    checker, reader = args.checker.resolve(strict=True), args.reader.resolve(strict=True)
    if any(args.out.resolve().is_relative_to(f) for f in roots):
        ap.error("write to a new directory outside the input copies")

    def batches():
        init = [("LeanSDK", "Init."+stem, lib/"Init"/(stem+".olean")) for stem in INIT]
        if args.init_only:
            yield "single", reports(checker, reader, init, env)
        else:
            for items in groups(tc, ml):
                yield "single", reports(checker, reader, items, env)
        with_imports = dict(env, LEAN_PATH=str(lib))
        for item in init:
            yield "imports", reports(checker, reader, [item], with_imports, True)

    write(args.out, batches())


if __name__ == "__main__":
    main()
