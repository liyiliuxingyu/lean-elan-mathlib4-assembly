#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check field domains, mixed actions and substitution of the type parameter."""
from record_tests import run, require

USERS = {
    "Cast": "cast castEta castCases castBeta".split(),
    "Right": "right rightProjection rightCases rightBeta".split(),
    "Left": "left leftEta leftCases leftBeta".split(),
}
PASS = [x for names in USERS.values() for x in names]+["imported", "importedRec"]
BLOCKED = {"bad": "BadResult", "dep": "Dependent", "extra": "Extra"}
WRONG = [("cast", "right"), ("right", "cast"), ("castEta", "leftEta"),
         ("leftEta", "castEta"), ("castCases", "rightCases"), ("rightCases", "leftCases"),
         ("leftCases", "castCases"), ("castBeta", "rightBeta"), ("rightBeta", "castBeta"),
         ("leftBeta", "castBeta"), ("imported", "left"), ("importedRec", "rightCases")]
SAME = [("right", "imported"), ("imported", "right")]


def damage(img, change):
    w = img.word

    def typ(k):
        return w(w(img.value("DataFields."+k)+8)+24)

    def field_slot(k, rec):
        # Consume A. The minor adds one binder between A and the field.
        t = w(typ(k+(".rec" if rec else ".mk"))+24)
        if rec:
            t = w(w(t+24)+16)
        return t+16

    def external(k, rec):
        field = w(field_slot(k, rec))
        if k.endswith("Right"):
            field = w(field+24)
        return w(field+16)

    nat, switch = (external(k, False) for k in ("Cast", "Left"))
    require(nat != switch and external("Right", False) == nat, "missing external domains")
    for key, users in USERS.items():
        root = "DataFields."+key
        ctor = img.value(root+".mk")
        affected = dict.fromkeys(users, "unsupported")
        change(ctor+48, b"\1", affected)
        change(ctor+24, 3, affected)
        change(img.value(root)+60, b"\0", affected)
        change(ctor+32, 5, affected)
        change(ctor+40, 5, affected)
        # Both types are individually valid. The eliminator must retain
        # the type selected by the constructor, even under two binders.
        minor = field_slot(key, True)
        require(external(key, True) == external(key, False), "unexpected minor", key)
        alternate = "Alternate"+key
        require(external(alternate, True) != external(key, True), "unchanged domain", key)
        # Redirect only this minor's field. Rewriting the arrow itself
        # could also change other declarations that share the expression.
        change(minor, w(field_slot(alternate, True)), dict.fromkeys(users[-2:], "unsupported"))

    # Disallowing a bad data-family constructor also disables its users.
    for tag in ("on", "off"):
        change(img.value("DataFields.Switch."+tag)+48, b"\1",
               dict.fromkeys(USERS["Left"], "unsupported"))


if __name__ == "__main__":
    run(__doc__, "DataFields", PASS, BLOCKED, WRONG, SAME, damage)
