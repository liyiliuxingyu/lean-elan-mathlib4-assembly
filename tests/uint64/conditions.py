#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare compound conditions with native Lean and exercise both object formats."""
import argparse
import os
from pathlib import Path
import random
import subprocess
import tempfile

MASK = (1 << 64) - 1
PIN = b"d633083e56e123dccdbeb6ca4e392fa47ad54e5a"
WINDOW = """def inWindow (x lo hi : UInt64) : UInt64 :=
  if (lo ≤ x ∧ x < hi) ∨ (hi < lo ∧ (x ≥ lo ∨ ¬ hi ≤ x)) then 1 else 0
"""
HELPER = "def bump (x : UInt64) : UInt64 := x + 1\n"


def examples():
    yield WINDOW, lambda x, a, b: int(a <= x < b or b < a and (x >= a or x < b))
    tests = [
        ("if lo <= x ∧ x < hi then hi - x else lo",
         lambda x, a, b: b - x if a <= x < b else a),
        ("if x = lo ∨ x = hi ∧ ¬ x = 0 then 41 else 13",
         lambda x, a, b: 41 if x == a or (x == b and x != 0) else 13),
        ("if (x = lo ∨ x = hi) ∧ x ≠ 0 then 41 else 13",
         lambda x, a, b: 41 if (x == a or x == b) and x != 0 else 13),
        ("if ¬ (x < lo ∨ x > hi) then (x + hi) else lo",
         lambda x, a, b: x + b if a <= x <= b else a),
        ("if ¬ x > hi ∧ ¬ lo ≥ x ∨ ¬ x == lo ∧ ¬ x != hi then x else x + 3",
         lambda x, a, b: x if (x <= b and a < x) or (x != a and x == b) else x + 3),
        ("if ¬ ¬ (x ≤ hi ∧ ¬ lo ≠ hi) then 0xA5 else 3",
         lambda x, a, b: 165 if x <= b and a == b else 3),
        ("if (if x ≤ lo then lo else x) ≤ hi ∧ x ≠ hi then x else lo",
         lambda x, a, b: x if max(a, x) <= b and x != b else a),
        ("let t := x + 1; if ((t + 0) < hi ∨ x >= lo) ∧ t != lo then t else hi",
         lambda x, a, b: x + 1 if (((x + 1) & MASK) < b or x >= a) and ((x + 1) & MASK) != a else b),
        ("x + (if (bump lo) = x ∨ hi = bump x then bump hi else lo)",
         lambda x, a, b: x + (b + 1 if (a + 1) & MASK == x or b == (x + 1) & MASK else a)),
        ("if (x &&& lo) = hi ∧ ¬ (lo ||| hi) < x then 7 else 4",
         lambda x, a, b: 7 if x & a == b and a | b >= x else 4),
        ("if (x > lo /- ) ( /- nested -/ -/ ∨ x < hi) ∧ (lo : UInt64) != hi then x else 0",
         lambda x, a, b: x if (x > a or x < b) and a != b else 0),
        ("if ((x = lo)) ∨ lo != hi then (if x > hi ∧ hi > 0 then hi else lo) else x",
         lambda x, a, b: (b if x > b > 0 else a) if x == a or a != b else x),
        ("if (x < lo ∨ lo < hi) ∧ ((x + hi) : UInt64) ≥ lo then 3 else 5",
         lambda x, a, b: 3 if (x < a or a < b) and ((x + b) & MASK) >= a else 5),
    ]
    for i, (body, oracle) in enumerate(tests, 1):
        yield f"def condWord{i} (x lo hi : UInt64) : UInt64 := {body}\n", oracle


def cases():
    points = [(0, 0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), (1, 1, 0), (1, 1, 1),
              (4, 4, 7), (6, 4, 7), (7, 4, 7), (3, 4, 7), (7, 7, 4), (4, 7, 4),
              (MASK, 0, MASK), (0, MASK, 1), (MASK, MASK, 1), (1, MASK, 1),
              (MASK, MASK, MASK), (1 << 63, 1, MASK), (0, MASK, 0), (7, 2, 8),
              (1, 0, 2), (MASK, MASK-1, 0), (1, 2, 2), (5, 3, 5)]
    rng = random.Random(111)
    points.extend(tuple(rng.getrandbits(64) for _ in range(3)) for _ in range(8))
    return points


def reference():
    lines = [HELPER, *(s for s, _ in examples()), "def showCases (x lo hi : UInt64) : IO Unit := do\n"]
    for text, _ in examples():
        lines.append("  IO.println (" + text.split()[1] + " x lo hi)\n")
    lines.append("def main : IO Unit := do\n")
    lines.extend(f"  showCases {x} {a} {b}\n" for x, a, b in cases())
    return "".join(lines).encode()


def expected():
    return [str(fn(*v) & MASK).encode() for v in cases() for _, fn in examples()]


def require(ok, *reason):
    if not ok:
        raise ValueError(reason)


def official_check(lean, folder, env):
    ref = folder / "Conditions.lean"
    ref.write_bytes(reference())
    require(subprocess.check_output([lean, "--githash"], cwd=folder, env=env, timeout=180).strip() == PIN,
            "use the pinned 4.39 toolchain")
    p = subprocess.run([lean, "-j1", "--run", ref.name], cwd=folder, env=env, capture_output=True,
                       input=b"", timeout=3600)
    require(not p.returncode and p.stdout.splitlines() == expected() and not p.stderr,
            p.returncode, p.stdout[:1100], p.stderr[:300])
    print("Official Lean matched", len(expected()), "results", flush=True)


def exercise(lean, compiler, folder, official=None):
    env = dict(os.environ, PATH="", LEAN_PATH="", ELAN_HOME=str(folder / "unused"),
               HOME=str(folder), USERPROFILE=str(folder), TEMP=str(folder), TMP=str(folder))
    env.pop("LEAN_SYSROOT", None)
    if official:
        official_check(official, folder, dict(env, LEAN_SYSROOT=str(official.parent.parent),
                                             LEAN_PATH=str(official.parent.parent / "lib/lean")))

    def run(*args, data=b"", status=0):
        p = subprocess.run(args, cwd=folder, env=env, input=data, capture_output=True, timeout=300)
        require(p.returncode == status and bool(p.stderr) == bool(status),
                args, p.returncode, p.stderr[:230], data[:250])
        require(not status or not p.stdout, "partial output", args, data[:120])
        return p.stdout

    require((Path(__file__).resolve().parents[2] / "examples/Window.lean").read_text(encoding="utf-8") == WINDOW,
            "different Window example")
    count = 0
    for i, (text, fn) in enumerate(examples()):
        source = ((HELPER if "bump" in text else "") + text).encode()
        asm = run(compiler, "-", data=source)
        require(asm == run(lean, "--compile-u64", "-", data=source), "different assembly", i)
        raw = run(lean, "--compile-u64-o", "-", "-", data=source)
        require(raw == run(lean, "--assemble-u64", "-", "-", data=asm), "reassembly", i)
        require(asm == run(lean, "--disassemble-u64-o", "-", data=raw), "round trip", i)
        image = run(lean, "--compile-u64-exe", "-", "-", data=source)
        exe = folder / ("guard" + str(i) + (".exe" if os.name == "nt" else ""))
        run(lean, "--link-u64-o", "-", exe, data=raw)
        require(image == exe.read_bytes(), "link", i)
        for args in cases():
            want = fn(*args) & MASK
            got = run(exe, *map(str, args))
            require(got == f"{want}\n".encode(), i, text, args, got, want)
            count += 1
    print("Conditions matched", count, "native results and", i+1, "object round trips", flush=True)
    bad = ["x ∧ x = 0", "x = 0 ∨ y", "¬ x", "x = 0 ∧", "∨ x < y", "¬", "x < y ∧ ∨ x = 2",
           "(x < y", "x < y)", "((x < y)", "x = 0 ∨ (x + y)", "x = 0 ∧ ()",
           "(x < y) = x", "x < y < z", "x < y ∧ y = z = 0", "x = 0 ∧ 1 < 2", "x < y ∨ 1 = 0",
           "x = 0 ∨ absent = 1", "x = y ∨ (x : Nat) = 3", "x < y ∧ (x + ) = z",
           "x = x ∨ x < 18446744073709551616", "x ≠ x ∧ unknown = z", "x = y ∧ z < ¬ 1",
           "x = 0 ∧ (¬ (y = z) ∨ missing = x)", "(x = y) + 1 < z"]
    inputs = [f"def badGuard (x y z : UInt64) : UInt64 := if {test} then x else z\n".encode() for test in bad]
    prefix = b"def badGuard (x : UInt64) : UInt64 := if "
    inputs.extend(prefix + token for token in (b"\xc2", b"\xe2\x88", b"x = x \xe2\x88\xa7"))
    for text in inputs:
        run(compiler, "-", data=text, status=1)
        run(lean, "--compile-u64-o", "-", "-", data=text, status=1)
        run(lean, "--compile-u64-exe", "-", "-", data=text, status=1)
    print("Rejected", len(inputs), "bad conditions on three routes without partial output", flush=True)

    def guarded(test):
        return f"def stress (x y : UInt64) : UInt64 := if {test} then x else y\n".encode()

    for op in ("∧", "∨"):
        text = guarded((f"x < y {op} " * 400) + "x < y")
        asm = run(compiler, "-", data=text)
        obj = run(lean, "--compile-u64-o", "-", "-", data=text)
        require(run(lean, "--assemble-u64", "-", "-", data=asm) == obj, "deep assembly", op)
        require(run(lean, "--disassemble-u64-o", "-", data=obj) == asm, "deep object", op)
    for n in (15000, 15001):
        base = guarded("x < y" if n % 2 == 0 else "x >= y")
        many = guarded(("¬ " * n) + "x < y")
        require(run(compiler, "-", data=base) == run(compiler, "-", data=many), "negation parity")
    for test in ("("*15000 + "x < y" + ")"*15000,
                 ("x < y ∨ "*15000) + "x < y", ("x < y ∧ "*15000) + "x < y"):
        text = guarded(test)
        run(compiler, "-", data=text, status=1)
        run(lean, "--compile-u64-o", "-", "-", data=text, status=1)
        run(lean, "--compile-u64-exe", "-", "-", data=text, status=1)
    print("Deep conditions: 2 round trips, 2 negation chains, 9 bounded refusals", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("lean", type=Path)
    p.add_argument("compiler", type=Path)
    p.add_argument("--official", type=Path)
    p.add_argument("--scratch", type=Path)
    a = p.parse_args()
    with tempfile.TemporaryDirectory(dir=a.scratch) as temp:
        exercise(a.lean.resolve(strict=True), a.compiler.resolve(strict=True), Path(temp).resolve(),
                 a.official.resolve(strict=True) if a.official else None)
