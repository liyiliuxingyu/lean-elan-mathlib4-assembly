# SPDX-License-Identifier: Apache-2.0
"""Compare the assembly calculator to integer division and optionally Mathlib's release cache."""
import random
import subprocess
import sys


def cases():
    for base in range(11):
        for n in range(32):
            yield str(base), str(n)
    for base in (2, 3, 10, 10**8 - 1, 10**8, 10**8 + 1, 2**64 + 13, 2**127 - 1):
        for exponent in (1, 2, 3, 7, 8, 9, 15, 16, 17, 63, 64, 65):
            power = base**exponent
            for n in (power - 1, power, power + 1):
                yield str(base), str(n)
    random_source = random.Random(1719)
    for _ in range(100):
        base = random_source.getrandbits(random_source.randint(1, 140))
        n = random_source.getrandbits(random_source.randint(1, 1800))
        yield str(base), str(n)
    yield "000000002", "000000000000000001024"
    yield "00", "0" * 30 + "1"
    yield "2", str(2**4096 + 1)


def division_bounds(base, n):
    if base < 2 or n < 2:
        return 0, 0
    quotient, floor = n, 0
    while quotient >= base:
        quotient //= base
        floor += 1
    return floor, floor + (base**floor != n)


def main(reader, published=None):
    inputs = list(cases())
    expected_lines = []
    for b, n in inputs:
        expected = division_bounds(int(b), int(n))
        for command, answer in zip(("log", "clog"), expected):
            actual = subprocess.check_output([reader, command, b, n], text=True)
            if actual != f"{answer}\n":
                raise ValueError(f"{command} {b} {n}: expected {answer}, received {actual!r}")
        expected_lines.append(f"{expected[0]} {expected[1]}\n")
    if published:
        queries = "".join(f"{b} {n}\n" for b, n in inputs)
        actual = subprocess.check_output([published], input=queries, text=True)
        if actual != "".join(expected_lines):
            raise ValueError("published Mathlib results differ from the integer-division oracle")
    for args in (["log"], ["clog", "2"], ["log", "2", "-1"], ["clog", "", "0"],
                 ["log", "1", "2", "3"]):
        bad = subprocess.run([reader, *args], capture_output=True)
        if bad.returncode != 2 or bad.stdout or not bad.stderr:
            raise ValueError(f"invalid invocation {args} produced {bad!r}")
    source = "integer division and pinned Mathlib" if published else "integer division"
    print(f"{2 * len(inputs)} Nat.log / Nat.clog results match {source}")


if __name__ == "__main__":
    main(*sys.argv[1:])
