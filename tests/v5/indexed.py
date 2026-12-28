#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check propositions indexed by one of the two constructors of a payload type."""
from record_tests import run, require

USERS = {
    "Entered": "enter enterVia hold enterCases enterElim".split(),
    "Left": "leave leaveVia retain leaveCases leaveElim".split(),
}
PASS = [name for group in USERS.values() for name in group] + ["useBoth"]
BLOCKED = {"multi": "Pair", "aliasTag": "Alias", "shifted": "Advance",
           "recursive": "Different", "Different.brecOn": "Different"}
WRONG = [("enterVia", "leave"), ("leaveVia", "enter"),
         ("hold", "retain"), ("retain", "hold"),
         ("enterCases", "leaveCases"), ("leaveCases", "enterCases"),
         ("enterElim", "leaveElim"), ("leaveElim", "enterElim"),
         ("useBoth", "enter")]
SAME = [("enterVia", "enter"), ("leaveVia", "leave")]


def damage(img, change):
    w = img.word

    def typ(k):
        return w(w(img.value("Indexed."+k)+8)+24)

    def case_slot(k):
        # After the motive and x the minor returns M (tag x) (mk x).
        # Lean shares that application with the corresponding theorem
        # type. The constructor itself still has its original body.
        minor = w(w(typ(k+".rec")+24)+16)
        goal = w(minor+24)
        return w(goal+8)+16

    for k, names in USERS.items():
        root = "Indexed."+k
        family = img.value(root)
        ctor = img.value(root+".mk")
        rec = img.value(root+".rec")
        affected = dict.fromkeys(names+["useBoth"], "unsupported")
        uses_rec = dict.fromkeys(names[-2:], "unsupported")
        for offset in (16, 24, 48):
            change(family+offset, 1 if offset == 24 else 3, affected)
        for offset in range(56, 63):
            change(family+offset, b"\0" if offset == 58 else b"\1", affected)
        for offset in (24, 32, 40):
            change(ctor+offset, 1 if offset == 40 else 3, affected)
        change(ctor+48, b"\1", affected)
        # A field of type Event in place of Nat invalidates the tag application.
        change(typ(k+".mk")+16, w(typ(k)+16), affected)
        for offset in (24, 32, 40, 48):
            change(rec+offset, 3 if offset == 24 else 1, uses_rec)
        for offset in (64, 65):
            change(rec+offset, b"\1", uses_rec)
        # The proposition eliminator has no rules in v5. The list of
        # constructors is nonempty, but cannot be used in this slot.
        change(rec+56, w(family+40), uses_rec)
        other = "Left" if k == "Entered" else "Entered"
        src, alt = case_slot(k), case_slot(other)
        require(w(w(src)+16) == w(w(alt)+16), "different minor variables")
        # Redirect the whole minor in the recursor declaration only.
        change(w(typ(k+".rec")+24)+16, w(w(typ(other+".rec")+24)+16), uses_rec)
        # A more local change also affects the shared application in
        # the type of the dependent cases theorem, before its proof.
        change(src, w(alt), {
            names[-2]: ("rejected", "type", "kernel", "-"),
            names[-1]: ("unsupported", "proof", "recursor", root+".rec"),
        })


if __name__ == "__main__":
    run(__doc__, "Indexed", PASS, BLOCKED, WRONG, SAME, damage)
