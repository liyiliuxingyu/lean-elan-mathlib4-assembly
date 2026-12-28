#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check real split objects for the three-parameter record rules."""
from record_tests import run, require

BINARY = "apply projection eta cases beta same levels".split()
ACTION = "act recAct etaAct".split()
PASS = BINARY + ACTION + "add mul power".split()
BLOCKED = {"flipped": "Flip", "wrongCodomain": "Other", "extra": "Two"}
WRONG = [("apply", "eta"), ("projection", "apply"), ("cases", "recAct"),
         ("eta", "beta"), ("beta", "cases"), ("act", "eta"), ("recAct", "cases"),
         ("etaAct", "eta"), ("add", "beta"), ("mul", "etaAct"), ("power", "recAct")]
# These projections reduce to the same function applied to a and b.
SAME = [("act", "apply"), ("add", "apply")]


def damage(img, change):
    def params(name, arity):
        cell = img.word(img.word(img.value("Heterogeneous."+name)+8)+16)
        result = []
        for _ in range(arity):
            result.append(cell)
            cell = img.word(cell+16)
        require(cell == 1 and len(set(result)) == arity, name)
        return result

    def unsupported(names):
        return dict.fromkeys(names, "unsupported")

    for family, users in (("Binary", BINARY), ("Action", ACTION)):
        root = "Heterogeneous."+family
        ctor = img.value(root+".mk")
        blocked = unsupported(users)
        change(ctor+48, b"\1", blocked)                  # unsafe
        change(ctor+24, 3, blocked)                      # wrong ordinal
        change(img.value(root)+60, b"\0", blocked)      # wrong family flag
        change(ctor+32, 5, blocked)                      # missing parameter
        # Change the declaration's list pointer only. The three name
        # nodes are shared across both local families in current Lean.
        x, y, z = params(family, 3)
        motive, *rest = params(family+".rec", 4)
        require(rest == [x, y, z], family)
        for suffix in ("", ".mk"):
            cv = img.word(img.value(root+suffix)+8)
            change(cv+16, y, blocked)                    # only two levels
            change(cv+16, motive, blocked)               # extra level
        rec = img.word(img.value(root+".rec")+8)
        part = unsupported(["cases", "beta"] if family == "Binary" else ["recAct"])
        change(rec+16, x, part)                          # missing motive level
    # The recursors share the first cell. Give their motive the same
    # name as each family level in turn, keeping the rest intact.
    motive, x, y, z = params("Binary.rec", 4)
    require(params("Action.rec", 4) == [motive, x, y, z], "expected shared levels")
    for cell in (x, y, z):
        change(motive+8, img.word(cell+8), unsupported(["cases", "beta", "recAct"]))
    x, y, z = params("Binary", 3)
    require([x, y, z] == params("Action", 3), "expected shared level lists")
    for left, right in ((x, y), (x, z), (y, z)):
        change(left+8, img.word(right+8), "invalid")
    change(z+16, x, "invalid")             # cycle in level list


if __name__ == "__main__":
    run(__doc__, "Heterogeneous", PASS, BLOCKED, WRONG, SAME, damage)
