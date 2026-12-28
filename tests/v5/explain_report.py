#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Summarize lean-v5-check --explain output. Optionally require identical original verdicts."""
import argparse
from collections import Counter
import hashlib
from pathlib import Path

STATES = ("checked", "unsupported", "rejected")
WHY = set(("declaration expression literal metadata resolution unresolved ambiguous axiom opaque "
           "quotient inductive constructor recursor arguments circular reference-limit expression-limit "
           "kernel-limit kernel environment-limit").split())


def row(*items):
    return "\t".join(map(str, items)) + "\n"


def report(stream, reference=None):
    modules = []
    latest = Counter()
    verdicts, reasons, named = Counter(), Counter(), Counter()
    active = False
    grouped = None
    current = "-"
    digest = hashlib.sha256()
    for number, raw in enumerate(stream, 1):
        if not raw.endswith(b"\n") or b"\r" in raw or b"\0" in raw:
            raise ValueError(("expected complete LF-terminated rows from the checker", number))
        fields = raw[:-1].decode("utf-8").split("\t")
        kind = fields[0]
        original = raw
        if kind == "unit":
            if (active or grouped is False or len(fields) != 3 or fields[1] != str(len(modules))
                    or not fields[2]):
                raise ValueError(("invalid unit header", number))
            current = fields[2]
            active = grouped = True
        else:
            if grouped and not active:
                raise ValueError(("missing unit header", number))
            if grouped is None:
                grouped = False
            if kind == "module":
                stats = [sum(latest.values()), *(latest[s] for s in STATES)]
                if fields[1:] != list(map(str, stats)):
                    raise ValueError(("counts disagree", number, fields, stats))
                modules.append((len(modules), current, *stats))
                verdicts.update(latest)
                latest.clear()
                active = False
            elif kind in STATES:
                active = True
                if len(fields) != (2 if kind == "checked" else 5) or not all(fields[1:]):
                    raise ValueError(("expected --explain rows", number))
                latest[kind] += 1
                if kind != "checked":
                    phase, reason, symbol = fields[2:]
                    if phase not in ("header", "type", "proof") or reason not in WHY:
                        raise ValueError(("unexpected diagnostic", number, fields))
                    reasons[kind, phase, reason] += 1
                    if symbol != "-":
                        named[reason, symbol] += 1
                    original = row(*fields[:2]).encode()
            else:
                raise ValueError(("unexpected row", number))
        if reference is not None and reference.readline() != original:
            raise ValueError(("different baseline result", number))
        digest.update(original)
    if not modules or active or (reference is not None and reference.read(1)):
        raise ValueError("empty or incomplete report, or trailing baseline data")
    return modules, verdicts, reasons, named, digest.hexdigest()


def write(out, data):
    modules, verdicts, reasons, named, digest = data
    out.mkdir(exist_ok=False, parents=True)
    for filename, header, rows in [
            ("MODULES.tsv", ("unit", "path", "theorems", *STATES), modules),
            ("REASONS.tsv", ("result", "phase", "reason", "count"),
             ((*k, n) for k, n in sorted(reasons.items()))),
            ("REFERENCES.tsv", ("reason", "name", "count"),
             ((*k, n) for k, n in sorted(named.items(), key=lambda pair: (-pair[1], pair[0])))),
            ("SUMMARY.tsv", ("modules", "theorems", *STATES, "verdict_stream_sha256"),
             [(len(modules), sum(verdicts.values()), *(verdicts[k] for k in STATES), digest)])]:
        with (out / filename).open("x", encoding="utf-8", newline="") as dest:
            dest.write(row(*header))
            for fields in rows:
                dest.write(row(*fields))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--baseline", type=Path, help="corresponding original output without --explain")
    options = parser.parse_args()
    with options.report.open("rb") as source:
        if options.baseline is not None:
            with options.baseline.open("rb") as baseline:
                result = report(source, baseline)
        else:
            result = report(source)
    write(options.out, result)
    print("Verified", len(result[0]), "module reports and", sum(result[1].values()), "verdicts",
          result[-1])
