#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare native lookup output to the reviewed report, including collisions and corruption."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile

from proof_index import (CATALOG, HISTORY_CATALOG, OLD_CATALOG, REDUCTIONS_CATALOG,
                         SNAPSHOTS, require)

MISS = b"No matching record in this snapshot.\n"
BAD = b"Expected the reviewed Theorems.tsv and a non-empty query.\n"
LIMIT = b"Showing the first 50 matches. Use a longer prefix or --theorem.\n"


def check(tool, catalog, scratch):
    data = catalog.read_bytes()
    pin = sha256(data).hexdigest()
    reports = {catalog: report for report, (catalog, _, _) in SNAPSHOTS.items()}
    require(pin in reports, "check the input catalog")
    expected_report = reports[pin]
    calls = 0

    def run(mode, query, expected=b"", status=0, path=catalog):
        nonlocal calls
        calls += 1
        p = subprocess.run([tool, mode, path, query], cwd=scratch, capture_output=True, timeout=900)
        stdout = expected if not status else b""
        stderr = b"" if not status else expected
        require((p.returncode, p.stdout, p.stderr) == (status, stdout, stderr),
                (mode, query, p.returncode, p.stdout[:160], p.stderr[:160]))

    queries = ["Eq.symm", "Bool.bne_assoc", "Nat.add_comm", "Set.ext", "Ne.eq_1", "List.isEqv_cons₂",
               "Nat.le_trans", "Nat.succ_lt_succ", "Nat.pow_pos", "Nat.add_left_comm",
               "Nat.succ_mul", "Nat.mul_comm", "Char.ofNat._proof_1", "UInt8.toUInt64._proof_1"]
    exact = {k.encode(): bytearray() for k in queries}
    targets = {b"Init.Prelude", b"Mathlib.Data.UInt", b"Leanc", b"ProofWidgets.Util"}
    groups = {}
    prefixes = {k: [] for k in (b"Nat.", b"Eq.symm")}
    unit = None
    restored = sha256()
    units = 0
    for row in data.splitlines(keepends=True):
        op, name, *args = row.rstrip(b"\n").split(b"\t")
        if op == b"unit":
            unit = row
            current = args[0]
            restored.update(b"unit\t%d\t%s.olean\n" % (units, current.replace(b".", b"/")))
            units += 1
            if current in targets:
                groups[current] = bytearray(row)
            continue
        restored.update(row)
        if current in targets:
            groups[current].extend(row)
        if op == b"module":
            continue
        if name in exact:
            exact[name].extend(unit + row)
        for key, rows in prefixes.items():
            if len(rows) <= 50 and name.startswith(key):
                rows.append(unit + row)
    require(units == 12120 and restored.hexdigest() == expected_report, "original report did not round-trip")
    require(exact[b"Ne.eq_1"].count(b"unit\t") == 67, "lost a same-name occurrence")
    require(exact[b"Eq.symm"].startswith(b"unit\tm000655\tInit.Prelude\t"), "wrong ID")
    verdict = b"checked\tNat.add_comm\n" if pin != OLD_CATALOG else b"proof\tkernel-limit\tNat.succ_add\n"
    require(exact[b"Nat.add_comm"].endswith(verdict), "wrong Nat.add_comm verdict")
    for name in (b"Nat.le_trans", b"Nat.succ_lt_succ"):
        end = b"checked\t" + name + b"\n" if pin in (CATALOG, REDUCTIONS_CATALOG, HISTORY_CATALOG) else b"proof\tinductive\tNat.LE.below\n"
        require(exact[name].endswith(end), ("wrong order verdict", name))
    for name in (b"Nat.pow_pos", b"Nat.add_left_comm"):
        verified = exact[name].endswith(b"checked\t" + name + b"\n")
        require(verified == (pin in (CATALOG, REDUCTIONS_CATALOG)), ("wrong reduction verdict", name))
    for name in (b"Nat.succ_mul", b"Nat.mul_comm", b"Char.ofNat._proof_1"):
        verified = exact[name].endswith(b"checked\t" + name + b"\n")
        require(verified == (pin == CATALOG), ("wrong congruence verdict", name))
    if pin == CATALOG:
        require(exact[b"UInt8.toUInt64._proof_1"].endswith(b"proof\tkernel-limit\t-\n"),
                "intermediate depth limit confused with rejection")
    require(b"proof\tquotient\tQuot\n" in exact[b"Set.ext"], "wrong quotient")
    for key, result in exact.items():
        require(result, "missing test case")
        run("--theorem", key.decode(), result)
    require(len(prefixes[b"Nat."]) > 50 and 0 < len(prefixes[b"Eq.symm"]) <= 50, "prefix cases")
    for key, rows in prefixes.items():
        run("--prefix", key.decode(), b"".join(rows[:50]) + (LIMIT if len(rows) > 50 else b""))
    require(set(groups) == targets, "missing module")
    for key, result in groups.items():
        run("--proofs", key.decode(), result)
    require(groups[b"Mathlib.Data.UInt"].startswith(
        b"unit\tm007978\tMathlib.Data.UInt\t2265\t2255\t651\t618\n"), "wrong cross-platform ID")
    run("--proofs", "m007978", groups[b"Mathlib.Data.UInt"])
    run("--proofs", "m000655", groups[b"Init.Prelude"])
    for mode, key in [("--theorem", "Eq.sym"), ("--theorem", "eq.symm"),
                      ("--proofs", "m00797"), ("--prefix", "NoSuchLemma__")]:
        run(mode, key, MISS, 2)
    run("--theorem", "", BAD, 1)
    run("--prefix", "Eq\t", BAD, 1)
    other = scratch / "changed (catalog) !.tsv"
    # Damage the final byte while searching for an early record.
    other.write_bytes(data[:-1] + b" ")
    run("--theorem", "Eq.symm", BAD, 1, other)
    other.write_bytes(data[:4096])
    run("--proofs", "Init", BAD, 1, other)
    require(sha256(catalog.read_bytes()).hexdigest() == pin, "input changed")
    print("PASS -", calls, "queries, 67 duplicate-name hits, Unicode, 2 prefixes, 2 damaged catalogs")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tool", type=Path)
    p.add_argument("catalog", type=Path)
    p.add_argument("--scratch", type=Path)
    args = p.parse_args()
    with tempfile.TemporaryDirectory(dir=args.scratch) as td:
        check(args.tool.resolve(strict=True), args.catalog.resolve(strict=True), Path(td).resolve())
