#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Private reader fixtures for the small Nat rule. Only assembly reads these."""
import argparse
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from check import Part


def require(ok, *detail):
    if not ok:
        raise AssertionError(detail)


def image(folder, module, *, imports=(), spelling=("Nat", "zero", "succ"),
          data=True, tests=True, variant="", alias=""):
    p = Part(0)
    empty = p.array()
    deps = p.array(*(p.put(0, (p.name(k),), b"\0\1\0") for k in imports))
    names, infos = [], []
    root = p.name(spelling[0])
    zero, succ = (p.name(k, root) for k in spelling[1:])

    def register(k, tag, payload):
        names.append(k)
        infos.append(p.put(tag, (payload,)))

    def const(k):
        return p.put(4, (k, 1), bytes(8))

    def cv(k, ty):
        return p.put(0, (k, 1, ty))

    def binder(k, a, b):
        return p.put(k, (1, a, b), bytes(9))

    def pi(a, b):
        return binder(7, a, b)

    def app(a, b):
        return p.put(5, (a, b), bytes(8))

    def cons(a, b=1):
        return p.put(1, (a, b))

    n, z, s = map(const, (root, zero, succ))
    prop = p.put(3, (1,), bytes(8))
    uni = p.put(3, (p.put(1, (1,), bytes(8)),), bytes(8))
    if data:
        recursive = variant != "flat"
        flags = bytes([int(recursive), 0, 0, 0, 0, 0, 1])
        register(root, 5, p.put(0, (cv(root, uni), 1, 1, cons(root), cons(zero, cons(succ)), 1), flags))
        register(zero, 6, p.put(0, (cv(zero, n), root, 1, 1, 1), b"\0"))
        domain = prop if variant == "domain" else n
        ty = pi(domain, n) if recursive else n
        register(succ, 6, p.put(0, (cv(succ, ty), root, 3, 1, 3 if recursive else 1),
                                bytes([int(variant == "unsafe")])))
    if alias:
        label = p.name("Nat")
        if alias != "Nat":
            label = p.name(alias, label)
        register(label, 0, p.put(0, (cv(label, uni),), b"\0"))
    if tests:
        # ∀ P : Nat → Prop, P 2 → P (succ (succ zero)). A lambda returning
        # its argument is well-typed exactly when the two numbers agree.
        b0 = p.put(0, (1,), bytes(8))
        b1 = p.put(0, (3,), bytes(8))
        pred = pi(n, prop)

        def literal(num):
            return p.put(9, (p.put(0, (2*num+1,)),), bytes(8))

        def unary(num):
            expr = z
            for _ in range(num):
                expr = app(s, expr)
            return expr

        def add(label, x, y):
            k = p.name(label)
            ty = pi(pred, pi(app(b0, x), app(b1, y)))
            body = binder(6, pred, binder(6, app(b0, x), b0))
            register(k, 2, p.put(0, (cv(k, ty), body, 1)))

        add("two", literal(2), unary(2))
        if variant == "range":
            add("zero", literal(0), z)
            add("one", literal(1), unary(1))
            add("limit", literal(64), unary(64))
            add("different", literal(1), unary(2))
            add("large", literal(65), unary(65))
            for key, lit in [
                ("string", p.put(1, (1,))),
                ("even", p.put(0, (2,))),
                ("size", p.put(0, (1,), size=24)),
                ("immediate", 1),
                ("empty", p.put(0, (), bytes(8))),
            ]:
                add(key, p.put(9, (lit,), bytes(8)), z)
            add("after", z, literal(0))
    mod = p.put(0, (deps, p.array(*names), p.array(*infos), empty, empty, 1, 1), b"\0")
    (folder / (module+".olean")).write_bytes(p.finish(mod))


def verify(exe, tmp):
    env = dict(os.environ, PATH="", LEAN_PATH=str(tmp), HOME=str(tmp), ELAN_HOME=str(tmp/"unused"))
    image(tmp, "Limits", variant="range")
    image(tmp, "Peano", tests=False)
    image(tmp, "Direct", imports=["Peano"], data=False)
    image(tmp, "Missing", data=False)
    image(tmp, "BadDomain", variant="domain")
    image(tmp, "Flat", variant="flat")
    image(tmp, "Unsafe", variant="unsafe")
    image(tmp, "Other", spelling=("Other", "zero", "succ"))
    image(tmp, "Reversed", spelling=("Nat", "succ", "zero"))
    image(tmp, "Different", spelling=("Nat", "zero", "next"))
    image(tmp, "Extra", alias="zero")
    image(tmp, "Clash", alias="succ", data=False, tests=False)
    image(tmp, "TwoSources", imports=["Peano", "Clash"], data=False)
    image(tmp, "LocalClash", imports=["Clash"])
    count = 0

    def run(args, code, data=b""):
        nonlocal count
        p = subprocess.run([exe, *args], cwd=tmp, env=env, input=data, capture_output=True, timeout=240)
        count += 1
        require(p.returncode == code, args, p.returncode, p.stdout[:500], p.stderr[:160])
        return p.stdout

    expected = (b"checked\ttwo\nchecked\tzero\nchecked\tone\nchecked\tlimit\n"
                b"rejected\tdifferent\tproof\tkernel\t-\n")
    for key in (b"large", b"string", b"even", b"size", b"immediate", b"empty"):
        expected += b"unsupported\t"+key+b"\ttype\tliteral\t-\n"
    expected += b"checked\tafter\nmodule\t12\t5\t6\t1\n"
    out = run(["--explain", "Limits.olean", "--all"], 1)
    require(out == expected, out, expected)
    require(run(["--explain", "--batch"], 1, b"Limits.olean\0") == expected)
    for stem in ("Missing", "BadDomain", "Flat", "Unsafe", "Other", "Reversed", "Different", "Extra"):
        result = run(["--explain", stem+".olean", "--all"], 1)
        require(result.startswith(b"unsupported\ttwo\t") and result.endswith(b"module\t1\t0\t1\t0\n"),
                stem, result)
    for stem in ("TwoSources", "LocalClash"):
        result = run(["--explain", stem+".olean", "--all", "--lean-path"], 1)
        require(result.startswith(b"unsupported\ttwo\ttype\tliteral\t"), stem, result)
    require(run(["Direct.olean", "two", "--lean-path"], 0) == b"")
    require(run(["Direct.olean", "two", "Peano=Peano.olean"], 0) == b"")
    report = run(["--explain", "--library", "--lean-path"], 1,
                 b"Direct\0TwoSources\0Clash\0Peano\0Limits\0Missing\0")
    require(b"unit\t0\tDirect.olean\nchecked\ttwo\n" in report and
            b"unit\t1\tTwoSources.olean\nunsupported\ttwo\ttype\tliteral\t" in report and
            b"unit\t4\tLimits.olean\n"+expected in report and
            b"unit\t5\tMissing.olean\nunsupported\ttwo\ttype\tunresolved\tNat\n" in report,
            report[:650])
    print("v5 small Nat:", count, "commands, local, imported, ambiguous, malformed and wrong proofs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checker", type=Path)
    parser.add_argument("--scratch", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(dir=args.scratch) as temp:
        verify(args.checker.resolve(strict=True), Path(temp).resolve())
