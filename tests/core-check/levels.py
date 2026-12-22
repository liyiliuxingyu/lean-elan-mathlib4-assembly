#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the standalone level interner and Sort conversion on the same inputs."""
import argparse
from itertools import product
import os
from pathlib import Path
import random
import shutil
import subprocess
import tempfile


def pairs():
    # Every pair of one-step terms on zero and three independent parameters.
    atoms = list("0abc")
    terms = atoms + [x+"+" for x in atoms] + [
        x+y+op for x, y, op in product(atoms, atoms, "mi")]
    yield from product(terms, repeat=2)
    rng = random.Random(0x374C)

    def expr(depth):
        if not depth or not rng.randrange(4):
            return rng.choice("0abcd")
        x = expr(depth-1)
        return x+"+" if not rng.randrange(4) else x+expr(depth-1)+rng.choice("mi")

    for _ in range(400):
        x, y, z = [expr(3) for _ in range(3)]
        yield x, y
        yield x+y+"m", y+x+"m"
        yield x+y+"m+", x+"+"+y+"+m"
        yield x+y+z+"ii", x+y+"m"+z+"i"
        yield x+y+z+"mi", x+y+"i"+x+z+"im"
        yield x+y+"i", x+y+"m"
        yield x+y+"i", y+x+"i"
        yield x+y+"i"+z+"m", x+y+z+"mi"
        yield x+"+", x
        yield x+"0i", "0"
    yield "abmcmdmemfmgm", "gfmemdmcmbmam"
    yield "abmcmdmemfmgm", "abmcmdmemfm"
    yield "abcdefgiiiiii", "0"
    yield "abcdefgiiiiii", "abcdefgiiiiii0m"
    yield "a"+"+"*400+"b"+"m", "a"+"+"*400
    yield "a"+"+"*400+"b"+"m", "ba"+"+"*400+"m"
    yield "a"+"+"*400, "a"+"+"*144


def value(code, env):
    stack = []
    for c in code:
        if c == "+":
            stack[-1] += 1
        elif c in "mi":
            b = stack.pop()
            stack[-1] = 0 if c == "i" and b == 0 else max(stack[-1], b)
        else:
            stack.append(env[c])
    x, = stack
    return x


def equivalent(a, b):
    # For a fixed zero/positive partition, imax makes no further decisions.
    # Recover the minimum and expose each unbounded term in isolation. The
    # high test value exceeds the sum of both successor counts plus one.
    params = sorted(set(a+b) - set("0+mi"))
    high = len(a+b) + 2
    for pos in product((0, 1), repeat=len(params)):
        env = dict(zip(params, pos))
        env["0"] = 0
        if value(a, env) != value(b, env):
            return False
        for key in params:
            if env[key]:
                env[key] = high
                if value(a, env) != value(b, env):
                    return False
                env[key] = 1
    return True


def run(cmd, data, expected, items, **options):
    p = subprocess.run(cmd, input=data, capture_output=True, timeout=240, **options)
    if p.returncode or p.stderr:
        raise ValueError((cmd, p.returncode, p.stderr[:200], p.stdout[:200]))
    if p.stdout != expected:
        for i, (actual, want) in enumerate(zip(p.stdout, expected)):
            if actual != want:
                raise ValueError((cmd[0], i, items[i], chr(actual), chr(want)))
        raise ValueError(("output length", cmd[0], len(p.stdout), len(expected)))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("driver", type=Path)
    ap.add_argument("--toolchain", type=Path, help="also run Lean.Level.isEquiv with a copied 4.39 SDK")
    args = ap.parse_args()
    driver = args.driver.resolve(strict=True)
    items = list(dict.fromkeys(pairs()))
    data = "".join(a+b+"\n" for a, b in items).encode()
    expected = bytes(48 + equivalent(a, b) for a, b in items)
    run([driver], data, expected, items)
    print("level equivalence:", len(items), "pairs,", expected.count(b"1"), "equal,",
          expected.count(b"0"), "unequal, both assembly paths agree")
    # Eight variables: identical syntax succeeds. A permutation exceeds
    # the exact fallback limit and must conservatively decline.
    big = "abmcmdmemfmgmhm"
    backwards = "hgmfmemdmcmbmam"
    limited = [(big, big), (big, backwards)]
    run([driver], "".join(x+y+"\n" for x, y in limited).encode(), b"10", limited)
    for bad in (b"0", b"ab", b"+\n", b"aaa\n", b"X\n", b"0"*1025+b"\n"):
        if subprocess.run([driver], input=bad, capture_output=True, timeout=60).returncode != 2:
            raise ValueError("accepted invalid driver input")
    if args.toolchain:
        tc = args.toolchain.resolve(strict=True)
        lean = tc / "bin" / ("lean.exe" if os.name == "nt" else "lean")
        with tempfile.TemporaryDirectory() as d:
            if Path(d).resolve().is_relative_to(tc):
                raise ValueError("scratch directory must be outside the toolchain")
            src = Path(__file__).with_name("Levels.lean")
            shutil.copyfile(src, Path(d)/src.name)
            env = dict(os.environ, LEAN_SYSROOT=str(tc), LEAN_PATH=str(tc/"lib/lean"),
                       HOME=d, TEMP=d, TMP=d, LEAN_NUM_THREADS="1", ELAN_HOME=str(Path(d)/"no-elan"))
            run([lean, "-j1", "--run", src.name], data, expected, items, cwd=d, env=env)
        print("Lean.Level.isEquiv: all pairs agree")


if __name__ == "__main__":
    main()
