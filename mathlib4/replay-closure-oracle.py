#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit native --replay-module rows or kernel-check deferred changes with imports."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
LEAN_HASH = "6caaee842e9495688c1567e78c0e68dbb96942aa"
CLOSED = "verified-closed"
RELATIVE = "verified-relative"
OTHER = "unverified"
CLASSICAL = "classical-tautology"


def read_rows(path, modules):
    rows = defaultdict(dict)
    last = None
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            module, status, text = line.rstrip("\n").split("\t")
            if (module not in modules or status not in (CLOSED, RELATIVE, OTHER) or
                    not text.isascii() or not text.isdecimal() or str(int(text)) != text or
                    not line.endswith("\n")):
                raise ValueError(f"{path}:{number}: invalid replay row")
            if module != last and module in rows:
                raise ValueError(f"{path}:{number}: duplicate module group {module}")
            last = module
            group = rows[module]
            ordinal = int(text)
            if group and ordinal <= next(reversed(group)):
                raise ValueError(f"{path}:{number}: non-increasing declaration ordinal")
            group[ordinal] = status
    return rows


def read_ledger(path):
    proofs = {}
    classical = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        mod, status, name = line.split("\t")
        key = mod, name
        if status == CLASSICAL and key not in classical:
            classical.add(key)
        elif status in (CLOSED, RELATIVE) and key not in proofs:
            proofs[key] = status
        else:
            raise ValueError(f"invalid or repeated previous ledger entry: {line!r}")
    return proofs, classical


def raw_status_check(reader, module, path, expected):
    run = subprocess.run([reader, "--replay-all", path], stdout=subprocess.PIPE, text=True)
    actual = "".join(f"{status}\t{ordinal}\n" for ordinal, status in expected.items())
    if run.returncode != int(OTHER in expected.values()) or run.stdout != actual:
        raise ValueError(f"{module}: raw module replay differs from compressed closure")


def inspect(batch, catalog, rows, args, binary, prefix, env):
    with tempfile.TemporaryDirectory(prefix="inspect-", dir=binary.parent) as work:
        work = Path(work)
        archives = []
        for module in batch:
            filename, digest = catalog[module]
            raw_archive = (args.archives / filename).read_bytes()
            if hashlib.sha256(raw_archive).hexdigest() != digest:
                raise ValueError(f"{module}: archive SHA-256 mismatch")
            archive = work / filename
            archive.write_bytes(raw_archive)
            archives.append(archive)
        subprocess.run([args.leantar, "--jobs", "1", "-f", "-C", work, "-x", *archives],
                       check=True, stdout=subprocess.DEVNULL)
        files = {}
        for path in work.rglob("*.olean"):
            key = path.as_posix().split("/lib/lean/")[-1][:-6].replace("/", ".")
            if key in files:
                raise ValueError(f"{key}: duplicate module image")
            files[key] = path
        if files.keys() != set(batch):
            raise ValueError(f"unexpected extracted module set: {files.keys() ^ set(batch)}")
        request = work / "request.tsv"
        with request.open("w", encoding="utf-8") as out:
            for module in batch:
                records = rows.get(module, {})
                if args.olean:
                    raw_status_check(args.olean, module, files[module], records)
                selected = [str(i) for i, status in records.items() if status != OTHER]
                print(module, files[module], *selected, sep="\t", file=out)
        result = subprocess.check_output([binary, prefix, request], env=env, text=True)
    return result.splitlines()


def check(batch, lines, rows, mathlib, previous, classical, totals, proofs, init, changed):
    data = iter(lines)
    for module in batch:
        header = next(data, "").split("\t")
        if len(header) != 3 or header[:2] != [module, "module"]:
            raise ValueError(f"{module}: missing official module record")
        counts = totals["Mathlib" if module in mathlib else "dependencies"]
        counts["modules"] += 1
        counts["declarations"] += int(header[2])
        for ordinal, status in rows.get(module, {}).items():
            fields = next(data, "").split("\t")
            if len(fields) != 4 or fields[:2] != [module, str(ordinal)]:
                raise ValueError(f"{module}: official module and native ordinal disagree at {ordinal}")
            _, _, name, verdict = fields
            counts[status] += 1
            key = module, name
            classical.discard(key)
            if status == OTHER:
                if verdict != "skipped":
                    raise ValueError(f"{module}: unexpected kernel result for {ordinal}")
                continue
            if verdict not in ("accepted", "deferred"):
                raise ValueError(f"{module}: missing kernel check at {ordinal}")
            if status == CLOSED and verdict != "accepted":
                raise ValueError(f"{module}: closed theorem needs an external constant: {name}")
            if module not in mathlib:
                continue
            if key in proofs:
                raise ValueError(f"{module}: duplicate canonical theorem name {name}")
            proofs[key] = status
            init[status, verdict] += 1
            if status != previous.get(key):
                kind = "new" if key not in previous else "reclassified"
                changed.append((module, kind, status, name, verdict))
    if next(data, None) is not None:
        raise ValueError(f"{batch[-1]}: surplus official theorem records")


def read_deferred(path, mathlib):
    pending = defaultdict(list)
    seen = set()
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            fields = line.rstrip("\n").split("\t")
            if len(fields) != 5 or not line.endswith("\n"):
                raise ValueError(f"{path}:{number}: expected five columns and a newline")
            module, kind, status, name, verdict = fields
            if (module not in mathlib or not name or kind not in ("new", "reclassified") or
                    status not in (CLOSED, RELATIVE) or verdict not in ("accepted", "deferred") or
                    (status == CLOSED and verdict != "accepted")):
                raise ValueError(f"{path}:{number}: invalid change")
            if (module, name) in seen:
                raise ValueError(f"{path}:{number}: repeated theorem {module} {name}")
            seen.add((module, name))
            if verdict == "deferred":
                pending[module].append(name)
    return pending


def recheck(args, pending, binary, prefix, env):
    # A short-lived Lean process owns each environment. Restore only one
    # batch at a time, dropping its entire scratch tree before the next.
    modules = sorted(pending)
    checked = []
    for i in range(0, len(modules), args.batch_size):
        batch = modules[i:i + args.batch_size]
        expected = sorted(f"{mod}\t{name}" for mod in batch for name in pending[mod])
        with tempfile.TemporaryDirectory(prefix="imports-", dir=binary.parent) as directory:
            tree = Path(directory) / "selected"
            subprocess.run([args.ltar, "--restore-module", tree, args.archives,
                            prefix / "lib/lean", *batch], check=True)
            paths = [tree / ".lake/build/lib/lean"]
            paths.extend(sorted(tree.glob(".lake/packages/*/.lake/build/lib/lean")))
            request = Path(directory) / "request.tsv"
            request.write_text("".join(row + "\n" for row in expected), encoding="utf-8")
            result = subprocess.check_output([binary, prefix, request, "--recheck", *paths],
                                             env=env, encoding="utf-8")
            if sorted(result.splitlines()) != [row + "\taccepted" for row in expected]:
                raise ValueError(f"{batch}: unexpected kernel recheck results")
            checked.extend(result.splitlines())
        print(f"checked {i + len(batch)}/{len(modules)} modules, {len(checked)} proofs",
              file=sys.stderr)
    for row in sorted(checked):
        print(row)


def build_oracle(work, prefix):
    source = work / "ReplayClosureOracle.lean"
    shutil.copyfile(HERE / source.name, source)
    binary = work / "inspect"
    subprocess.run([prefix / "bin/lean", "-c", "oracle.c", source.name], cwd=work, check=True)
    subprocess.run([prefix / "bin/leanc", "-leanshared", "-O2", "-o", binary,
                    "oracle.c", "-lleanshared"], cwd=work, check=True)
    return binary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", default="lean")
    parser.add_argument("--leantar", default="leantar")
    parser.add_argument("--archives", type=Path, required=True)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--rows", type=Path, help="native Mathlib closure TSV")
    source.add_argument("--changes", type=Path, help="kernel-check deferred records in a changes TSV")
    parser.add_argument("--ltar", type=Path, help="mathlib-ltar for --changes")
    parser.add_argument("--batch-size", type=int, default=1, help="import roots per --changes batch")
    parser.add_argument("--olean", type=Path, help="also compare raw --replay-all results")
    parser.add_argument("--previous", type=Path, default=HERE / "proof-results.tsv")
    parser.add_argument("--output", type=Path, help="new proof ledger path for --rows")
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    if args.changes:
        if not args.ltar or args.batch_size < 1 or args.output or args.olean:
            parser.error("--changes requires --ltar, positive --batch-size and no --output/--olean")
    else:
        if args.jobs < 1 or not args.output or args.output.exists():
            parser.error("--rows requires a positive job count and a new --output file")
        if subprocess.check_output([args.leantar, "--version"], text=True).strip() != "leantar 0.1.15":
            parser.error("expected leantar 0.1.15")
    if subprocess.check_output([args.lean, "--githash"], text=True).strip() != LEAN_HASH:
        parser.error("expected Lean 4.19.0")
    prefix = Path(subprocess.check_output([args.lean, "--print-prefix"], text=True).strip())
    env = os.environ.copy()
    env["LD_LIBRARY_PATH"] = os.pathsep.join(filter(None, [str(prefix / "lib/lean"),
                                                           env.get("LD_LIBRARY_PATH")]))
    catalog = {}
    for manifest in ("catalog-full-corpus.tsv", "cache-dependencies.tsv"):
        for line in (HERE / manifest).read_text(encoding="utf-8").splitlines():
            module, filename, digest = line.split("\t")
            if module in catalog:
                raise ValueError(f"duplicate manifest module {module}")
            catalog[module] = filename, digest
        if manifest == "catalog-full-corpus.tsv":
            mathlib = set(catalog)
    if args.changes:
        pending = read_deferred(args.changes, mathlib)
        if not pending:
            print("no deferred changes", file=sys.stderr)
            return
        with tempfile.TemporaryDirectory(prefix="recheck-oracle-") as scratch:
            binary = build_oracle(Path(scratch), prefix)
            recheck(args, pending, binary, prefix, env)
        return
    previous, classical = read_ledger(args.previous)
    missing = classical.copy()
    rows = read_rows(args.rows, catalog)
    totals = defaultdict(Counter)
    proofs, init, changed = {}, Counter(), []
    modules = list(catalog)
    batches = [modules[i:i + 24] for i in range(0, len(modules), 24)]
    with tempfile.TemporaryDirectory(prefix="closure-oracle-") as scratch:
        binary = build_oracle(Path(scratch), prefix)

        def run(batch):
            return inspect(batch, catalog, rows, args, binary, prefix, env)

        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            for batch, lines in zip(batches, pool.map(run, batches)):
                check(batch, lines, rows, mathlib, previous, missing, totals, proofs, init, changed)
    for group, expected in (("Mathlib", (6306, 790502, 319670)), ("dependencies", (335, 51297, 4231))):
        counts = totals[group]
        theorems = counts[CLOSED] + counts[RELATIVE] + counts[OTHER]
        if (counts["modules"], counts["declarations"], theorems) != expected:
            raise ValueError(f"unexpected pinned {group} totals: {counts}")
    if missing or previous.keys() - proofs.keys():
        raise ValueError(f"lost {len(missing)} classical records or {len(previous.keys() - proofs.keys())} proofs")
    if any(previous[key] == CLOSED and proofs[key] != CLOSED for key in previous):
        raise ValueError("previously closed theorem now depends on an assumed declaration type")
    records = [f"{mod}\t{status}\t{name}\n" for (mod, name), status in proofs.items()]
    records.extend(f"{mod}\t{CLASSICAL}\t{name}\n" for mod, name in classical)
    with args.output.open("x", encoding="utf-8") as out:
        out.writelines(sorted(records))
    for label, counts in totals.items():
        print(label, dict(counts), file=sys.stderr)
    print("Mathlib Init checks", dict(init), file=sys.stderr)
    print("changes", dict(Counter((kind, status, verdict) for _, kind, status, _, verdict in changed)),
          file=sys.stderr)
    for change in sorted(changed):
        print(*change, sep="\t")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
