# SPDX-License-Identifier: Apache-2.0
"""Seeded closed terms plus mutations of dependent applications and binders."""
from pathlib import Path
from random import Random
import sys


def generate(depth, budget, pick):
    if budget < 1 or pick(5) == 0:
        return f"B{pick(depth)}" if depth and pick(2) == 0 else f"S{pick(3)}"
    branch = pick(12)
    t = f"S{pick(3)}"
    first = generate(depth, budget-1, pick)
    if branch < 5:
        kind = "L" if branch < 3 else "P"
        return f"{kind}{pick(4)} {t if pick(2) else first} {generate(depth+1,budget-1,pick)}"
    if branch < 7:
        return f"A {first} {generate(depth,budget-1,pick)}"
    if branch == 7:
        return f"M {first}"
    universe = f"S{int(t[1])+1}"
    if branch < 10:
        return f"Z {universe} {t} {generate(depth+1,budget-1,pick)}"
    if branch == 10:
        return f"A L0 {universe} {generate(depth+1,budget-1,pick)} {t}"
    return f"Z {first} {generate(depth,budget-1,pick)} {generate(depth+1,budget-1,pick)}"


def mutations(path):
    starts = ("beta-under-pi-", "zeta-under-pi-", "deep-beta-", "family|", "apply|",
              "lift-over-binder|", "beta-", "zeta-", "eta-", "proof-vs-data-", "bad-eta-")
    seeds = [line.split("|") for line in path.read_text().splitlines() if line.startswith(starts)]
    rng = Random(934)
    pick = rng.randrange
    for i in range(16000):
        label, _, _, term, expected = rng.choice(seeds)
        left, right = term.split(), expected.split()
        edit = left if pick(2) else right
        for _ in range(1+pick(3)):
            j = pick(len(edit))
            tag = edit[j][0]
            if tag in "SB":
                edit[j] = rng.choice("SB") + str(pick(5))
            elif tag in "LP":
                edit[j] = rng.choice("LP") + str(pick(4))
            else:
                edit[j] = "M " + edit[j]
        yield f"{i}-{label}", " ".join(left), " ".join(right)


if __name__ == "__main__":
    # The two placeholders are replaced by --report. The independent
    # kernel process evaluates the actual inputs and checks both outcomes.
    pick = Random(387739).randrange
    for i in range(14000):
        term = generate(0, pick(1,7), pick)
        expected = generate(0, pick(1,3), pick) if pick(3) == 0 else f"S{pick(4)}"
        print(i, 0, 0, term, expected, sep="|")
    for label, term, expected in mutations(Path(sys.argv[1])):
        print(label, 0, 0, term, expected, sep="|")
