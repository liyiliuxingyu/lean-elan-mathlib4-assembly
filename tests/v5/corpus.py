#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare both views of trusted v5 modules and write a portable name index."""
import argparse
from collections import Counter
import hashlib
import os
from pathlib import Path
import subprocess


KINDS = "axiom definition theorem opaque quotient inductive constructor recursor".split()
FIELDS = ["parts", "imports", "declarations", *KINDS]
VIEWS = ("full", "public")


def inputs(toolchain, mathlib):
    """Match the scope of the assembly export, including package modules with C output."""
    cache = Path(".lake/build/lib/lean")
    yield "Mathlib", mathlib / cache, Path("Mathlib.olean")
    for source in (mathlib / "Mathlib").rglob("*.lean"):
        yield "Mathlib", mathlib / cache, source.relative_to(mathlib).with_suffix(".olean")
    for package in (mathlib / ".lake/packages").iterdir():
        ir = package / ".lake/build/ir"
        for c in ir.rglob("*.c"):
            yield package.name, package / cache, c.relative_to(ir).with_suffix(".olean")
    lib = toolchain / "lib/lean"
    for f in lib.rglob("*.olean"):
        yield "LeanSDK", lib, f.relative_to(lib)


def groups(toolchain, mathlib):
    items, size = [], 0
    seen = set()
    for lib, base, rel in sorted(inputs(toolchain, mathlib), key=lambda x: (x[0], x[2].as_posix())):
        path = (base / rel).resolve(strict=True)
        name = ".".join(rel.with_suffix("").parts)
        if (lib, name) in seen or any(c in lib+name+str(path) for c in "\n\r\t"):
            raise ValueError(f"duplicate or invalid module name {lib}/{name}")
        seen.add((lib, name))
        length = 0
        for part in [path, Path(str(path)+".server"), Path(str(path)+".private")]:
            if part == path or part.exists():
                if not part.resolve(strict=True).is_relative_to(base) or not part.is_file():
                    raise ValueError(f"external or missing input {part}")
                length += part.stat().st_size
        if items and (len(items) == 192 or size + length > 110*1024**2 or lib != items[0][0]):
            yield items
            items, size = [], 0
        items.append((lib, name, path))
        size += length
    if items:
        yield items


def run(tool, args, paths, reference=False):
    sep = b"\n" if reference else b"\0"
    stdin = b"".join(str(path).encode("utf-8") + sep for path in paths)
    p = subprocess.run([tool, *args], input=stdin, capture_output=True, timeout=1200)
    if p.returncode or p.stderr:
        raise RuntimeError((tool.name, p.returncode, paths[0], p.stderr[:300]))
    return p.stdout.replace(b"\r\n", b"\n") if reference else p.stdout


def compare(reader, oracle, items, view, expressions=False):
    args = ["--public"] if view == "public" else []
    paths = [path for _, _, path in items]
    actual = run(reader, [*args, "--batch-expr" if expressions else "--batch-list"], paths)
    expected = run(oracle, args + (["--expr"] if expressions else []), paths, reference=True)
    if actual != expected:
        off = next((i for i, (a, b) in enumerate(zip(actual, expected)) if a != b),
                   min(len(actual), len(expected)))
        raise ValueError((view, paths[0], off, actual[off:off+90], expected[off:off+90]))
    return actual


def records(blob):
    names = {}
    lines = bytearray()
    for line in blob.split(b"\n"):
        if not line:
            continue
        lines.extend(line + b"\n")
        fields = line.decode("utf-8").split("\t")
        if fields[0] == "module":
            numbers = [int(x) for x in fields[1:]]
            counts = Counter(names.values())
            if (len(numbers) != len(FIELDS) or numbers[2] != len(names)
                    or numbers[3:] != [counts[k] for k in KINDS]):
                raise ValueError("inconsistent summary")
            yield (names, numbers, bytes(lines))
            names, lines = {}, bytearray()
        else:
            tag, name = fields
            kind = tag.removeprefix("stored-")
            if not tag.startswith("stored-") or kind not in KINDS or not name or name in names:
                raise ValueError((tag, name))
            names[name] = kind
    if lines:
        raise ValueError("missing final module summary")


def row(*fields):
    return "\t".join(map(str, fields)) + "\n"


def write_index(dest, batches):
    dest.mkdir(parents=True, exist_ok=True)
    totals, digests = {}, {}
    with (dest/"MODULES.tsv").open("x", encoding="utf-8", newline="") as modules, \
         (dest/"DECLARATIONS.tsv").open("x", encoding="utf-8", newline="") as declarations:
        modules.write(row("library", "module", "view", *FIELDS))
        declarations.write(row("library", "module", "name", "public", "full"))
        for items, blobs in batches:
            views = [records(blobs[view]) for view in VIEWS]
            for (lib, module, _), full, public in zip(items, *views, strict=True):
                for view, (_, numbers, data) in zip(VIEWS, (full, public)):
                    key = (lib, view)
                    h = digests.setdefault(key, hashlib.sha256())
                    h.update(module.encode("utf-8") + b"\0" + data)
                    values = totals.setdefault(key, [0] * (1+len(FIELDS)))
                    for i, n in enumerate([1, *numbers]):
                        values[i] += n
                    modules.write(row(lib, module, view, *numbers))
                if full[1][1] != public[1][1]:
                    raise ValueError((module, "different imports count"))
                left, right = public[0], full[0]
                for name in sorted(left.keys() | right.keys()):
                    declarations.write(row(lib, module, name, left.get(name, "-"), right.get(name, "-")))
    with (dest/"RESULTS.tsv").open("x", encoding="utf-8", newline="") as report:
        report.write(row("library", "view", "modules", *FIELDS, "sha256"))
        for key in sorted(totals):
            report.write(row(*key, *totals[key], digests[key].hexdigest()))
    for view in VIEWS:
        values = [v for k, v in totals.items() if k[1] == view]
        print(view, "modules", sum(v[0] for v in values), "declarations", sum(v[3] for v in values),
              "theorems", sum(v[6] for v in values), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ("reader", "oracle", "toolchain", "mathlib", "out"):
        parser.add_argument("--" + opt, type=Path, required=True)
    parser.add_argument("--expressions", action="store_true", help="compare Expr traversal and write graph statistics")
    args = parser.parse_args()
    tc, ml = args.toolchain.resolve(strict=True), args.mathlib.resolve(strict=True)
    reader, oracle = args.reader.resolve(strict=True), args.oracle.resolve(strict=True)
    if any(args.out.resolve().is_relative_to(d) for d in (tc, ml)):
        parser.error("choose a separate output directory")
    os.environ["LEAN_SYSROOT"] = str(tc)
    os.environ["LEAN_PATH"] = str(tc/"lib/lean")
    os.environ["PATH"] = str(tc/"bin") + os.pathsep + os.environ.get("PATH", "")

    def batches():
        completed = 0
        for items in groups(tc, ml):
            yield items, {v: compare(reader, oracle, items, v, args.expressions) for v in VIEWS}
            completed += len(items)
            print("matched", completed, items[-1][0], items[-1][1], flush=True)
        if not completed:
            raise ValueError("no inputs")

    if args.expressions:
        from graph_report import report
        report(args.out, batches())
    else:
        write_index(args.out, batches())


if __name__ == "__main__":
    main()
