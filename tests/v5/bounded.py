#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check a parameter, a data field, and a proof depending on both."""
from record_tests import run, require

USERS = {
    "Same": "value proof eta cases beta sameNeutral Same.prop".split(),
    "Less": "lessValue lessProof lessEta lessCases lessBeta Less.prop".split(),
}
PASS = [x for names in USERS.values() for x in names] + (
    "finValue finProof finEta finCases finBeta finNeutral finEtaRev finEtaBoth two".split())
BLOCKED = {"reversed": "Reverse", "missing": "Missing", "extra": "Third",
           "Reverse.prop": "Reverse", "Missing.prop": "Missing", "Third.prop": "Third"}
WRONG = [("value", "lessValue"), ("lessValue", "value"),
         ("proof", "lessProof"), ("lessProof", "proof"),
         ("eta", "finEta"), ("finEta", "eta"),
         ("cases", "finCases"), ("finCases", "lessCases"),
         ("beta", "finBeta"), ("finBeta", "beta"),
         ("sameNeutral", "finNeutral"), ("finNeutral", "sameNeutral")]
# After projection or eliminator reduction both sides compute to x.
SAME = [("finValue", "lessValue"), ("lessValue", "finValue"),
        ("finBeta", "lessBeta"), ("lessBeta", "finBeta")]


def damage(img, change):
    w = img.word

    def typ(k):
        return w(w(img.value("Bounded."+k)+8)+24)

    def proof_slot(k, rec):
        # Drop n. In the recursor skip the motive, enter the minor,
        # then skip x. Return the domain slot of h, not the shared F.
        t = w(typ(k+(".rec" if rec else ".mk"))+24)
        if rec:
            t = w(w(t+24)+16)
        return w(t+24)+16

    for k, users in USERS.items():
        root = "Bounded."+k
        ctor = img.value(root+".mk")
        affected = dict.fromkeys(users, "unsupported")
        change(ctor+48, b"\1", affected)
        change(ctor+24, 3, affected)
        change(img.value(root)+60, b"\0", affected)
        change(ctor+32, 5, affected)
        change(ctor+40, 3, affected)
        other = "Less" if k == "Same" else "Same"
        rec_users = users[3:5]+(["sameNeutral"] if k == "Same" else [])
        for rec in (False, True):
            slot = proof_slot(k, rec)
            expr = w(slot)
            alt = w(proof_slot(other, rec))
            require(w(expr+16) == w(alt+16) and w(expr+8) != w(alt+8), "predicate", k)
            # Change just one occurrence of the relation or the
            # position of the bound. These are valid Expr pointers.
            dest = dict.fromkeys(rec_users, "unsupported") if rec else affected
            if rec:
                change(slot, alt, dest)
            else:
                # The other F has exactly the right type. This makes a
                # valid new constructor. Existing uses of the old F must
                # fail, including the declaration of the proof projection.
                prop = "Bounded."+k+".prop"
                swapped = {
                    users[0]: ("rejected", "type", "kernel", "-"),
                    users[1]: ("unsupported", "proof", "kernel", prop),
                    users[2]: ("unsupported", "type", "kernel", prop),
                    users[3]: ("rejected", "type", "kernel", "-"),
                    users[-1]: ("rejected", "proof", "kernel", "-"),
                }
                for user in rec_users[1:]:
                    swapped[user] = ("unsupported", "type", "recursor", "Bounded."+k+".rec")
                change(slot, alt, swapped)
            for bad in ("Reverse", "Missing"):
                change(slot, w(proof_slot(bad, rec)), dest)


if __name__ == "__main__":
    run(__doc__, "Bounded", PASS, BLOCKED, WRONG, SAME, damage)
