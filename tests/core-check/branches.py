#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check direct and imported branch, nullary, witness and decision proofs in v2, ltar, and split v5."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import shutil
import subprocess
import sys

from native import Fixture, HERE, require
from relations import build
sys.path.insert(0, str(HERE.parent/"v5"))
from proofs import Module, prepare

ORDER = ("OrderTests", "OrderForward")
ALTERNATIVES = ("AlternativeTests", "AlternativeForward")
BRANCH = ("BranchTests", "BranchForward")
WITNESS = ("WitnessTests", "WitnessForward")
DECISION = ("DecisionTests", "DecisionForward")
NULLARY = ("NullaryTests", "NullaryForward")
SINGLETON = ("SingletonTests", "SingletonForward")
PRODUCT = ("ProductTests", "ProductForward")
DEPENDENT = ("DependentTests", "DependentForward")
VARIANT = ("VariantTests", "VariantForward")
PEANO = ("PeanoTests", "PeanoForward")
DUAL = ("DualTests", "DualForward")
OPERATION = ("OperationTests", "OperationForward")


class V2(Module):
    """Use the same absolute-address test operations on a trusted v2 image."""
    def __init__(self, path):
        f = Fixture(path)
        self.images = {path: (f.base, f.data)}
        self.info = {name: off+f.base for name, off in f.infos.items()}

    def where(self, addr, n):
        p, (base, data) = next(iter(self.images.items()))
        require(base+96 <= addr and addr+n <= base+len(data), addr, n)
        return p, data, addr-base


def verify(exe, saved, work, split, stems):
    if stems == ORDER:
        good = ("start same next twice both first dependent induct trans lift fromZero "
                "anyStep atBase atStep toCopy viaCopy parallel backward").split()
        unsupported = ("skip", "fixed", "identity", "one", "extra", "aliasCtor")
        if split:
            unsupported += tuple(k+".brecOn" for k in
                                 ("From", "Copy", "Other", "Extra", "Alias", "Fixed", "NoStep", "Skip"))
        forwarded = ("localStart", "localStep", "localInduct", "importedInduct",
                     "importedNext", "importedTrans", "importedZero")
    elif stems == ALTERNATIVES:
        good = ("axis shade west center east neutral nested decide compose useCmp cmpBeta cmpRec "
                "signed other either pos neg neutralSigned carry countZero useBoth usePayload "
                "underBinder functional").split()
        unsupported = ("rejectFour", "rejectOdd", "rejectMixed", "rejectMissing",
                       "rejectRepeated", "rejectRecursive", "rejectUnknown")
        forwarded = ("acrossCenter", "acrossAxis", "acrossSigned", "acrossBoth",
                     "importedRec", "importedField", "importedOrd")
    elif stems == DUAL:
        good = ("useHas useRel useAct usePow useMap useMember useCast useOut useFn propCast "
                "propOut propFn actBeta powBeta memBeta mapEta memEta twice sameLevel underBinder "
                "distinct distinctMaps product recHas recRel recAct recPow recMap recMember recCast recOut "
                "recFn neutral computed").split()
        unsupported = ("high", "extra", "reverse", "higher")
        forwarded = ("foreignUse", "foreignRec", "acrossAct", "acrossMem", "acrossCast", "acrossMap")
    elif stems == OPERATION:
        good = ("defaultAt get useUnary useBinary usePred useRel twin nested levels beta betaRel "
                "betaBinary eta etaRel recPoint recDefault recUnary recBinary recPred recRel "
                "computed neutral two measured compared items maybe recMeasure recCompare recWrap "
                "recFirst wrapEta wrapBeta compareBeta measureBeta wrapLevels wrapNeutral "
                "compareNeutral").split()
        unsupported = ("third", "extra", "higher", "high")
        forwarded = ("acrossPoint", "acrossUnary", "acrossBinary", "acrossPred",
                     "acrossRel", "acrossDefault", "acrossCompare", "acrossWrap", "acrossItems")
    elif stems == VARIANT:
        good = ("optional absent present seqInd other empty head tail fold mapped neutral nested "
                "split left right same general proofLeft proofRight multi paired alternate "
                "useHead useBase stuck useLeft useRight useNone useSome").split()
        unsupported = ("swapped", "reversed", "tree", "extra", "high")
        forwarded = ("acrossMaybe", "acrossChain", "acrossFold", "acrossEither", "acrossChoice")
    elif stems == PEANO:
        good = ("induction parallel base step twice previous atZero blocked nested dependentStep "
                "neutral twoFamilies twoLevels").split()
        unsupported = ("binary", "reversed", "external")
        forwarded = ("importedStep", "importedInduction", "importedPrior", "importedSucc")
    elif stems == DEPENDENT:
        good = ("make first second other total property atProp receives concrete proofField "
                "nested levels same recursor eliminate select beta neutral eta rev totalEta "
                "filteredEta equalLevels Filtered.property").split()
        unsupported = ("extra", "wrong", "Wrong.all", "high")
        forwarded = ("acrossSecond", "acrossTotal", "acrossProof", "acrossEta", "acrossElim")
    elif stems == PRODUCT:
        good = ("pair first second twin useBoth withProof down lower other atProp levels nested "
                "recursor elim unbox recRaise recUp beta betaBox firstMk secondMk eta reverse "
                "equalLevels etaBoth upDown reverseUp neutral neutralSecond viaApp").split()
        unsupported = ("wrong", "extra", "high")
        forwarded = ("acrossPair", "acrossUse", "acrossBox", "acrossEta", "acrossRec")
    elif stems == SINGLETON:
        good = ("make other alt elim twin second recursor parallel apply zero one levels beta "
                "Unique.all Twin.all Different.all").split()
        unsupported = ("wrongOrder", "Reverse.all", "extra", "axiomField")
        forwarded = ("acrossField", "acrossUse", "acrossRec", "acrossDifferent")
    elif stems == NULLARY:
        good = ("eliminate impossible derives dependent parallel atProp data nested beta twoLevels "
                "monoVoid mono alt concrete stuck unitEta unitReverse bothVars monoEta "
                "etaArrow levelsEta emptyVars emptyOther voidVars voidOther").split()
        unsupported = ("unsupportedRec",)
        forwarded = ("acrossEmpty", "acrossUnique", "acrossMono", "acrossEta", "acrossBeta")
    elif stems == DECISION:
        good = ("fromNo fromYes cases twin noBeta yesBeta depends second other projected "
                "computed positive negative nested Answer.valid Other.valid").split()
        unsupported = ("extra", "axiomField")
        forwarded = ("acrossFlag", "acrossChoice", "acrossRecord")
    elif stems == WITNESS:
        good = "make alt pack lift map preserve eliminate dep forget oneBeta twoBeta".split()
        unsupported = ("extra",)
        forwarded = ("acrossPack", "acrossMap", "acrossWitness")
    else:
        good = ("inFirst inSecond parallel cases swap dependent "
                "signal color third lowBeta highBeta nested stuck").split()
        unsupported = ("wrongShape",)
        forwarded = ("useSignal", "flipChoice", "useHigh")
    module = stems[0]
    folder = work/"分支 测试"
    shutil.copytree(saved, folder)
    path = folder/(module+".olean")
    env = dict(os.environ, HOME=str(work), ELAN_HOME=str(work/"private"),
               LEAN_PATH=str(folder), PATH="")
    counts = [0, 0]
    mutations = 0

    def check(key, code=0, ext="olean", forward=False, args=(), core=False):
        stem = stems[int(forward)]
        name = key if forward else module+"."+key
        result = subprocess.run([exe, folder/(stem+"."+ext), name, *args], input=b"",
                                capture_output=True, cwd=work, env=env, timeout=90)
        require(result.returncode == code and not result.stdout and
                bool(result.stderr) == bool(code), stem, name, args, mutations,
                result.returncode, result.stdout[:120], result.stderr[:150])
        if code:
            require((not core and b"unsupported" in result.stderr) or
                    b"rejected by core" in result.stderr, mutations, key, result.stderr[:150])
        counts[code] += 1

    formats = ["olean"]
    if not split and path.with_suffix(".ltar").is_file():
        formats.append("ltar")
    for ext in formats:
        for key in good:
            check(key, ext=ext)
        for key in unsupported:
            check(key, 1, ext)
        for key in forwarded:
            check(key, 1, ext, True)
            check(key, 0, ext, True, ("--lean-path",))
            check(key, 0, ext, True, (module+"="+str(path.with_suffix("."+ext)),))
    if split:
        batch = subprocess.run([exe, path, "--all"], env=env, cwd=work, input=b"",
                               capture_output=True, timeout=120)
        rows = batch.stdout.decode("ascii").splitlines()
        expected = (["checked\t"+module+"."+k for k in good] +
                    ["unsupported\t"+module+"."+k for k in unsupported])
        require(batch.returncode == 1 and not batch.stderr and
                sorted(rows[:-1]) == sorted(expected) and
                rows[-1] == f"module\t{len(expected)}\t{len(good)}\t{len(unsupported)}\t0",
                batch.returncode, batch.stderr[:160], rows)

    # Parse only files created by the pinned Lean compilers. Mutate an
    # independent private copy, restore it on every path, invoke only ASM.
    m = (Module if split else V2)(path)
    word = m.word

    def val(key):
        return m.value(module+"."+key)

    def cv(key):
        return word(val(key)+8)

    def bad(key, slot, new, size=8, core=False):
        nonlocal mutations
        p, data, off = m.where(slot, size)
        raw = new.to_bytes(size, "little")
        require(data[off:off+size] != raw, "unchanged", mutations, key, slot, new)
        mutations += 1
        p.write_bytes(data[:off]+raw+data[off+size:])
        try:
            check(key, 1, core=core)
        finally:
            p.write_bytes(data)

    if stems == ORDER:
        order_changes(word, val, cv, bad, split)
    elif stems == ALTERNATIVES:
        alternative_changes(word, val, cv, bad, split)
    elif stems == VARIANT:
        variant_changes(word, val, cv, bad, split)
    elif stems == PEANO:
        peano_changes(word, val, cv, bad, split)
    elif stems in (PRODUCT, DEPENDENT, OPERATION, DUAL):
        product_changes(word, val, cv, bad, split, stems, m.value)
    elif stems == SINGLETON:
        singleton_changes(word, val, cv, bad, split)
    elif stems == NULLARY:
        nullary_changes(word, val, cv, bad, split)
    elif stems == DECISION:
        decision_changes(word, val, cv, bad, split)
    elif stems == WITNESS:
        witness_changes(word, val, cv, bad, split)
    else:
        branch_changes(word, val, cv, bad, split)
    print(f"{module} ({'v5' if split else 'v2'}): {sum(counts)} checks, "
          f"{counts[0]} accepted, {counts[1]} rejected or unsupported, "
          f"including {mutations} mutations")


def product_changes(word, val, cv, bad, split, stems, absolute):
    two_params = stems == DUAL
    dependent = stems == DEPENDENT
    operation = stems == OPERATION

    def after(tree, n, slot=24):
        for _ in range(n):
            tree = word(tree+slot)
        return tree

    if two_params:
        families = tuple((name, "rec"+name, other, 2, True) for name, other in (
            ("Has", "Rel"), ("Rel", "Has"), ("Act", "Pow"), ("Pow", "Act"),
            ("Map", "Twin"), ("Member", "Has"), ("Cast", "Out"), ("Out", "Cast"), ("Fn", "Out")))
    elif operation:
        families = (("Default", "recDefault", "Point", 1, False),
                    ("Point", "recPoint", "Unary", 1, False),
                    ("Unary", "recUnary", "Binary", 1, False),
                    ("Binary", "recBinary", "Unary", 1, False),
                    ("Pred", "recPred", "Rel", 1, False),
                    ("Rel", "recRel", "Twin", 1, False),
                    ("Measure", "recMeasure", "Compare", 1, False),
                    ("Compare", "recCompare", "Measure", 1, False),
                    ("Wrap", "recWrap", "First", 1, False),
                    ("First", "recFirst", "Wrap", 1, False))
    elif dependent:
        families = (("Bundle", "recursor", "Other", 2, True),
                    ("Total", "eliminate", "Bundle", 2, True),
                    ("Filtered", "select", "Wrong", 2, False))
    else:
        families = (
            ("Pair", "recursor", "Twin", 2, True), ("Both", "elim", "Pair", 2, True),
            ("Box", "unbox", "Raise", 1, False), ("Raise", "recRaise", "Up", 1, True),
            ("Up", "recUp", "Raise", 1, True))
    for name, key, other, count, dual in families:
        ty, ctor, rec = val(name), val(name+".mk"), val(name+".rec")
        for offset, value in ((16, 1), (24, 3), (32, word(val(other)+32)),
                              (40, word(val(other)+40)), (48, 3)):
            bad(key, ty+offset, value)
        for off in range(56, 63 if split else 59):
            bad(key, ty+off, 1 ^ (word(ty+56) >> (8*(off-56)) & 255), 1)
        bad(key, cv(name)+24, word(cv("High" if operation or two_params else "TooHigh")+24))
        bad(key, ctor+16, word(cv(other)+8))
        for offset, value in ((24, 3), (32, 1), (40, 1), (40, 7)):
            bad(key, ctor+offset, value)
        bad(key, ctor+48, 1, 1)
        bad(key, cv(name+".mk")+24, word(cv(other+".mk")+24))
        bad(key, rec+16, word(val(other+".rec")+16))
        for offset, value in ((24, 1), (32, 3), (40, 1), (48, 1), (56, 1)):
            bad(key, rec+offset, value)
        for offset in (64, 65):
            bad(key, rec+offset, 1, 1)
        bad(key, cv(name+".rec")+24, word(cv(other+".rec")+24))
        for part in (name, name+".mk", name+".rec"):
            labels = word(cv(part)+16)
            bad(key, cv(part)+16, 1)
            if part.endswith(".rec"):
                bad(key, labels+8, word(word(labels+16)+8))
                if dual:
                    bad(key, labels+8, word(word(word(labels+16)+16)+8))
                labels = word(labels+16)
            if dual:
                bad(key, labels+16, 1)
                bad(key, labels+8, word(word(labels+16)+8))
                bad(key, word(labels+16)+16, labels)
        # Purposely corrupt the formal vector in the constructor result.
        # Pair A A at a common universe must still require distinct formals.
        fields = 1 if two_params else count
        target = after(word(cv(name+".mk")+24), count+fields)
        head = after(target, count, 8)
        levels = word(head+16)
        bad(key, head+16, 1)
        if dual:
            tail = word(levels+16)
            bad(key, levels+16, 1)
            bad(key, tail+16, levels)
            bad(key, levels+8, word(tail+8))
            bad(key, tail+8, word(levels+8))
            if name in ("Pair", "Bundle"):
                bad("equalLevels", tail+8, word(levels+8))
        rules = word(rec+56)
        rule = word(rules+8)
        bad(key, rules+16, rules)
        bad(key, rule+8, word(cv(other+".mk")+8))
        bad(key, rule+16, 1)
        other_rule = word(word(val(other+".rec")+56)+8)
        bad(key, rule+24, word(other_rule+24))
        body = after(word(rule+24), count+fields+2)
        bad(key, body+8, word(body+16))
        if fields == 2:
            bad(key, body+16, word(word(body+8)+16))

        if two_params:
            # A constructor is applied to A, B and exactly one field.
            # Its rule consumes that field, not the two parameters.
            bad(key, ctor+40, 5)
            bad(key, rule+16, 5)
            bad(key, target+16, word(word(target+8)+16))
            bad(key, word(target+8)+16, word(target+16))
            if name == "Map":
                bad("sameLevel", tail+8, word(levels+8))
            domain = word(after(word(cv(name+".mk")+24), 2)+16)
            minor = word(after(word(cv(name+".rec")+24), 3)+16)
            rhs = word(after(word(rule+24), 4)+16)
            for depth, f in enumerate((domain, word(minor+16), rhs)):
                # Swap A with B beneath different numbers of binders.
                first = word(f+16)
                a, b = 2*depth+3, 2*depth+1
                require(word(first+8) in (a, b), name, depth)
                bad(key, first+8, b if word(first+8) == a else a)
                if name in ("Has", "Rel", "Member", "Act", "Pow"):
                    second = word(word(f+24)+16)
                    require(word(second+8) in (a+2, b+2), name, depth)
                    bad(key, second+8, b+2 if word(second+8) == a+2 else a+2)
                    bad(key, word(f+24)+24, first)
                else:
                    bad(key, word(f+24)+8, a+2)
            # A transparent annotation must have an actual, safe identity
            # body, a single formal and the right universe at each use.
            if name in ("Member", "Out", "Cast"):
                source = absolute("semiOutParam" if name == "Cast" else "outParam")
                binder = word(source+16)
                bad(key, source+40, 0, 1)
                bad(key, word(source+8)+16, 1)
                bad(key, binder+24, word(binder+16))
                bad(key, word(binder+24)+8, 3)
                bad(key, word(source+8)+24, binder)
                for part in (name, name+".mk"):
                    arg = word(after(word(cv(part)+24), int(name == "Out"))+16)
                    func = word(arg+8)
                    lvls = word(func+16)
                    lev = word(lvls+8)
                    bad(key, func+16, 1)
                    bad(key, lvls+8, word(lev+8))
                    bad(key, lvls+16, lvls)
                    bad(key, func+8, word(cv("Map")+8))
                    bad(key, arg+16, func)
        if operation and name in ("Compare", "Measure", "First", "Wrap"):
            ctor_domain = word(after(word(cv(name+".mk")+24), 1)+16)
            minor = word(after(word(cv(name+".rec")+24), 2)+16)
            minor_domain = word(minor+16)
            rhs_domain = word(after(word(rule+24), 3)+16)
            for field in (ctor_domain, minor_domain, rhs_domain):
                if name in ("Compare", "Measure"):
                    result = after(field, 2 if name == "Compare" else 1)
                    # No argument levels are allowed for a closed result.
                    bad(key, result+16, word(cv(name)+16))
                    bad(key, result+8, word(cv("Flag.on")+8))
                    bad(key, result+8, word(cv("Rel")+8))
                else:
                    head = word(field+8)
                    bad(key, field+16, head)
                    bad(key, head+16, 1)
                    # The record cannot use itself as its own parameter
                    # family. Another record or a constructor also fails.
                    for alien in (name, "Unary", "Maybe.full"):
                        bad(key, head+8, word(cv(alien)+8))
            dependency = {"Compare": "Flag", "Measure": "Counter",
                          "First": "Maybe", "Wrap": "Seq"}[name]
            bad(key, val(dependency)+40, 1)
            bad(key, val(dependency)+57, 1, 1)
        if operation and name in ("Unary", "Binary", "Pred", "Rel"):
            # The same field is open over A at depths 0, 1, 2. Replacing
            # even one binder by the motive, field or a fresh variable
            # must fail, including a forged RHS with a valid minor type.
            ctor_domain = word(after(word(cv(name+".mk")+24), 1)+16)
            minor = word(after(word(cv(name+".rec")+24), 2)+16)
            minor_domain = word(minor+16)
            rhs_domain = word(after(word(rule+24), 3)+16)
            for depth, field in enumerate((ctor_domain, minor_domain, rhs_domain)):
                a = word(field+16)
                require(word(a+8) == 2*depth+1, name, depth)
                bad(key, a+8, 2*depth+3)
                if name in ("Binary", "Rel"):
                    inner = word(field+24)
                    bad(key, inner+16, a)
                if name in ("Pred", "Rel"):
                    last = after(field, 1 if name == "Rel" else 0)
                    bad(key, last+24, a)
                else:
                    bad(key, field+24, a)
        if dependent:
            # Change B x to B B or x x in the constructor, its minor and its
            # computational rule. The reifier must check all three telescopes.
            ctor_domain = word(after(word(cv(name + ".mk")+24), 3)+16)
            minor = word(after(word(cv(name + ".rec")+24), 3)+16)
            minor_domain = word(word(minor+24)+16)
            rhs_domain = word(after(word(rule+24), 5)+16)
            for app in (ctor_domain, minor_domain, rhs_domain):
                bad(key, app+8, word(app+16))
                bad(key, app+16, word(app+8))
            # A result at a different universe cannot be accepted just
            # because its fields have the same arity.
            result = after(word(cv(name)+24), 2)
            bad(key, result+8, word(word(word(cv(name)+24)+16)+8))

    # A projection is not a free selector. The subject, module and
    # checked ordinal have to agree for both inference and reduction.
    if two_params:
        projections = (("Has.test", "useHas", 2, "Rel"), ("Rel.test", "useRel", 2, "Has"),
                       ("Act.act", "useAct", 2, "Pow"), ("Pow.pow", "usePow", 2, "Act"),
                       ("Map.run", "useMap", 2, "Twin"), ("Member.mem", "useMember", 2, "Has"),
                       ("Cast.cast", "useCast", 2, "Out"), ("Out.cast", "useOut", 2, "Cast"),
                       ("Fn.run", "useFn", 2, "Out"))
    elif operation:
        projections = (("Default.get", "defaultAt", 1, "Point"),
                       ("Point.get", "get", 1, "Default"),
                       ("Unary.run", "useUnary", 1, "Binary"),
                       ("Binary.run", "useBinary", 1, "Unary"),
                       ("Pred.test", "usePred", 1, "Rel"),
                       ("Rel.test", "useRel", 1, "Twin"),
                       ("Compare.run", "compared", 1, "Measure"),
                       ("Measure.run", "measured", 1, "Compare"),
                       ("First.item", "maybe", 1, "Wrap"),
                       ("Wrap.items", "items", 1, "First"))
    elif dependent:
        projections = (("Bundle.fst", "first", 2, "Other"), ("Bundle.snd", "second", 2, "Other"),
                       ("Total.snd", "total", 2, "Bundle"), ("Filtered.val", "property", 2, "Wrong"),
                       ("Filtered.property", "property", 2, "Wrong"))
    else:
        projections = (("Pair.fst", "first", 2, "Twin"), ("Pair.snd", "second", 2, "Twin"),
                       ("Box.down", "down", 1, "Up"), ("Up.down", "other", 1, "Raise"))
    for proj, key, count, other in projections:
        node = after(word(val(proj)+16), count+1)
        bad(key, node+8, word(cv(other)+8))
        for value in (2, 5, 39):
            bad(key, node+16, value)
        if count == 2:
            bad(key, node+16, 4-word(node+16))

    if two_params:
        # A, B and the codomain are all open here. An eta proof about one
        # function cannot be reused for another at the very same type.
        goal = after(word(cv("distinctMaps")+24), 6)
        left = word(goal+8)
        bad("distinctMaps", goal+16, word(left+16), core=True)
        bad("distinctMaps", left+16, word(goal+16), core=True)
        return

    if operation:
        # r x y does not entail r x x or r y y. Both altered statements
        # are well typed and must be rejected by the native kernel.
        goal = after(word(cv("betaRel")+24), 5)
        left = word(goal+8)
        bad("betaRel", goal+16, word(left+16), core=True)
        bad("betaRel", left+16, word(goal+16), core=True)
        return

    # Keep both fields well typed but substitute the wrong component.
    # Only the kernel's equality test should reject this attempted eta.
    goal = after(word(cv("equalLevels")+24), 4)
    pair = word(goal+16)
    left, right = word(pair+8), word(pair+16)
    bad("equalLevels", pair+16, word(left+16), core=True)
    bad("equalLevels", left+16, right, core=True)
    if dependent:
        # Both operands typecheck on their own. Projections from different
        # subjects, families or levels must not be interchangeable.
        body = after(word(val("levels")+16), 7)
        right, left = word(body+16), word(word(body+8)+16)
        bad("levels", right+16, word(left+16), core=True)
        bad("levels", left+16, word(right+16), core=True)
        goal = after(word(cv("same")+24), 4)
        bad("same", goal+16, word(word(goal+8)+16), core=True)


def singleton_changes(word, val, cv, bad, split):
    for key, other in (("make", "other"), ("other", "make"), ("make", "alt"),
                       ("recursor", "parallel"), ("parallel", "recursor"),
                       ("elim", "twin"), ("second", "elim")):
        bad(key, val(key)+16, word(val(other)+16), core=True)

    for name, key, other in (("Unique", "recursor", "Twin"), ("Twin", "parallel", "Unique")):
        ty, rec, ctor = val(name), val(name+".rec"), val(name+".mk")
        for off, value in ((16, 5), (24, 3), (32, word(val(other)+32)),
                           (40, word(val(other)+40)), (48, 3)):
            bad(key, ty+off, value)
        for off in range(56, 63 if split else 59):
            bad(key, ty+off, 1 ^ (word(ty+56) >> (8*(off-56)) & 255), 1)
        bad(key, cv(name)+16, 1)
        bad(key, cv(name)+24, word(cv("Same")+24))
        bad(key, ctor+16, word(cv(other)+8))
        for off, new in ((24, 3), (32, 1), (40, 1), (40, 5)):
            bad(key, ctor+off, new)
        bad(key, ctor+48, 1, 1)
        bad(key, cv(name+".mk")+16, 1)
        bad(key, cv(name+".mk")+24, word(cv(other+".mk")+24))
        bad(key, rec+16, word(val(other+".rec")+16))
        for off, value in ((24, 1), (32, 3), (40, 1), (48, 1), (56, 1)):
            bad(key, rec+off, value)
        for off in (64, 65):
            bad(key, rec+off, 1, 1)
        bad(key, cv(name+".rec")+16, 1)
        bad(key, cv(name+".rec")+24, word(cv(other+".rec")+24))
        labels = word(cv(name+".rec")+16)
        bad(key, labels+8, word(word(labels+16)+8))
        bad(key, labels+16, 1)
        rules = word(rec+56)
        rule = word(rules+8)
        bad(key, rules+16, rules)
        bad(key, rule+8, word(cv(other+".mk")+8))
        bad(key, rule+16, 1)
        other_rule = word(word(val(other+".rec")+56)+8)
        bad(key, rule+24, word(other_rule+24))
        body = word(rule+24)
        for _ in range(4):
            body = word(body+24)
        bad(key, body+8, word(body+16))  # apply the field to itself

        # The projection must resolve in the subject's module and at its
        # actual universe. A missing field is never a valid projection.
        label = name+".all"
        proj = word(word(word(val(label)+16)+24)+24)
        for replacement in (other, "Same", "Different", "Pretend"):
            bad(label, proj+8, word(cv(replacement)+8))
        for value in (3, 2, 33):
            bad(label, proj+16, value)
        # A forged recursive field or a relation implemented by an axiom
        # cannot establish a valid inductive schema, even in a hypothesis.
        field = word(word(word(cv(name+".mk")+24)+24)+16)
        goal = word(word(field+24)+24)
        relation = word(word(word(goal+8)+8)+8)
        for replacement in (name, other, "Pretend", "Forged", "Same.refl", "Same.rec"):
            bad(key, relation+8, word(cv(replacement)+8))
        bad(key, relation+16, 1)
        levels = word(relation+16)
        bad(key, levels+16, levels)
        bad(key, levels+8, 1)
        bad(key, goal+16, word(word(goal+8)+16))


def nullary_changes(word, val, cv, bad, split):
    for key, other in (("dependent", "parallel"), ("parallel", "dependent"),
                       ("mono", "alt"), ("alt", "mono"),
                       ("emptyVars", "emptyOther"), ("emptyOther", "emptyVars"),
                       ("voidVars", "voidOther"), ("voidOther", "voidVars"),
                       ("unitEta", "monoEta")):
        bad(key, val(key)+16, word(val(other)+16), core=True)
    # Reversing this swap introduces an undeclared universe in monoEta.
    bad("monoEta", val("monoEta")+16, word(val("unitEta")+16))
    # Eta needs a unique well-formed constructor, even in a term with no
    # reference to it or the recursor. Never equate two empty-type variables.
    bad("bothVars", val("One.star")+40, 3)
    bad("bothVars", val("One")+40, 1)
    if split:
        bad("bothVars", val("One")+61, 0, 1)
        bad("monoEta", val("Single")+61, 0, 1)
    for name, key, other, child in (
            ("Zero", "eliminate", "One", None), ("One", "dependent", "Twin", "star"),
            ("Void", "monoVoid", "Single", None), ("Single", "mono", "Other", "tip")):
        ind, rec = val(name), val(name+".rec")
        other_rec = val(other+".rec")
        poly = name in ("Zero", "One")
        for off in (16, 24, 48):
            bad(key, ind+off, 3)
        for off in (32, 40):
            bad(key, ind+off, word(val(other)+off))
        for off in range(56, 63 if split else 59):
            bad(key, ind+off, 1 ^ (word(ind+56) >> (8*(off-56)) & 255), 1)
        bad(key, cv(name)+16, 1 if poly else word(cv("One")+16))
        bad(key, cv(name)+24, word(cv("Single" if poly else "One")+24))
        bad(key, rec+16, word(other_rec+16))
        for off, value in ((24, 3), (32, 3), (40, 1), (48, 1 if child else 3)):
            bad(key, rec+off, value)
        for off in (64, 65):
            bad(key, rec+off, 1, 1)
        label = cv(name+".rec")
        bad(key, label+16, 1)
        bad(key, label+24, word(cv(other+".rec")+24))
        if poly:
            levels = word(label+16)
            bad(key, levels+8, word(word(levels+16)+8))    # aliased motive and type labels
            bad(key, levels+16, 1)
        if child is None:
            bad(key, rec+56, word(other_rec+56))
            continue
        full = name+"."+child
        ctor = val(full)
        bad(key, ctor+16, word(cv(other)+8))
        for off in (24, 32, 40):
            bad(key, ctor+off, 3)
        bad(key, ctor+48, 1, 1)
        bad(key, cv(full)+16, 1 if poly else word(cv("One")+16))
        bad(key, cv(full)+24, word(cv(other+(".point" if poly else ".top"))+24))
        rules = word(rec+56)
        rule = word(rules+8)
        bad(key, rec+56, 1)
        bad(key, rules+16, rules)
        bad(key, rule+8, word(cv(other)+8))
        bad(key, rule+16, 3)
        bad(key, rule+24, word(word(word(other_rec+56)+8)+24))
        # The second lambda must return the minor, not the motive.
        body = word(word(word(rule+24)+24)+24)
        bad(key, body+8, 3)

    # A neutral data argument cannot use the K rule for propositions.
    # Turn the type of h into p a and leave the target p (rec a x).
    h_type = word(cv("stuck")+24)
    for _ in range(4):
        h_type = word(h_type+24)
    antecedent = word(h_type+16)
    major_app = word(antecedent+16)
    minor = word(word(major_app+8)+16)
    bad("stuck", antecedent+16, minor, core=True)


def variant_changes(word, val, cv, bad, split):
    # Proofs with both terms in scope: changing the last variable checks
    # iota, constructor choice and neutrality, not merely parsing.
    def final_body(key):
        slot = val(key)+16
        while word(word(slot)) >> 56 == 6:
            slot = word(slot)+24
        require(word(word(slot)) >> 56 == 0, "expected variable", key)
        return slot

    for first, second in (("useHead", "useBase"), ("useLeft", "useRight"),
                          ("useSome", "useNone"), ("stuck", "useBase")):
        bad(first, final_body(first), word(final_body(second)), core=True)
        if first != "stuck":
            bad(second, final_body(second), word(final_body(first)), core=True)
    for key, other in (("seqInd", "other"), ("other", "seqInd"),
                       ("general", "alternate"), ("optional", "seqInd")):
        bad(key, val(key)+16, word(val(other)+16), core=True)

    shapes = (("Maybe", "optional", "Chain", "none", "some"),
              ("Chain", "seqInd", "Other", "nil", "cons"),
              ("Other", "other", "Chain", "nil", "cons"),
              ("Either", "split", "Choice", "left", "right"),
              ("Choice", "general", "Either", "left", "right"),
              ("Alternate", "alternate", "Choice", "left", "right"))
    for name, key, other, first, second in shapes:
        ty, rec = val(name), val(name+".rec")
        bad(key, ty+16, 1)
        bad(key, ty+24, 3)
        for off in (32, 40):
            bad(key, ty+off, word(val(other)+off))
        bad(key, ty+48, 3)
        for off in range(56, 63 if split else 59):
            bad(key, ty+off, 1 ^ (word(ty+56) >> (8*(off-56)) & 255), 1)
        bad(key, ty+56, 2, 1)
        bad(key, cv(name)+16, 1)
        bad(key, cv(name)+24, word(cv(name+"."+first)+24))
        pair = word(ty+40)
        bad(key, pair+16, 1)
        bad(key, word(pair+16)+8, word(pair+8))
        # Declared universes must be distinct even at equal actual levels.
        if first == "left":
            for suffix in ("", ".left", ".right", ".rec"):
                params = word(cv(name+suffix)+16)
                bad(key, word(params+16)+8, word(params+8))
                if suffix == ".rec":
                    bad(key, word(word(params+16)+16)+8, word(params+8))

        for i, ctor in enumerate((first, second)):
            label = name+"."+ctor
            x = val(label)
            bad(key, x+16, word(cv(other)+8))
            bad(key, x+24, 1 if i else 3)
            bad(key, x+32, 1)
            bad(key, x+40, 7)
            bad(key, x+48, 1, 1)
            bad(key, cv(label)+16, 1)
            bad(key, cv(label)+24, word(cv(name+"."+(first if i else second))+24))
            result = word(cv(label)+24)
            while word(result) >> 56 == 7:
                result = word(result+24)
            # Require both type parameters in the right slots, then the
            # exact family head and its full vector of levels.
            while word(result) >> 56 == 5:
                bad(key, result+16, word(cv(name)+24))
                result = word(result+8)
            require(word(result) >> 56 == 4, "expected family", label)
            bad(key, result+8, word(cv(other)+8))
            bad(key, result+16, 1)

        bad(key, rec+16, word(val(other+".rec")+16))
        bad(key, cv(name+".rec")+16, 1)
        for off, value in ((24, 1), (32, 3), (40, 1), (48, 3)):
            bad(key, rec+off, value)
        for off in (64, 65):
            bad(key, rec+off, 1, 1)
        bad(key, cv(name+".rec")+24, word(cv(other+".rec")+24))
        rules = word(rec+56)
        left, right = word(rules+8), word(word(rules+16)+8)
        bad(key, rec+56, 1)
        bad(key, rules+8, right)
        bad(key, word(rules+16)+16, rules)
        for row, wrong in ((left, right), (right, left)):
            bad(key, row+8, word(wrong+8))
            bad(key, row+16, 7)
            bad(key, row+24, word(wrong+24))
        if first != "nil":
            continue
        # c x xs (rec A M n c xs). Replacing the final tail with the
        # head, the family, or any other argument must never be accepted.
        rhs = word(right+24)
        for _ in range(6):
            rhs = word(rhs+24)
        head = word(rhs+16)
        for i in (0, 2, 3, 4, 5):
            arg = word(head+16)
            require(word(arg+8) == 2*i+1, "unexpected recursive argument", i)
            bad(key, head+16, word(cv(name)+24))
            bad(key, arg+8, 3)
            head = word(head+8)
        bad(key, head+8, word(cv(other+".rec")+8))
        bad(key, head+16, 1)
        levels = word(head+16)
        bad(key, levels+16, levels)
        bad(key, levels+8, word(word(levels+16)+8))
        for node in (levels, word(levels+16)):
            bad(key, word(node+8)+8, word(cv(name)+8))
        bad(key, rhs+8, word(rhs+16))
        bad(key, rhs+16, word(rhs+8))


def peano_changes(word, val, cv, bad, split):
    for key, other in (("induction", "parallel"), ("parallel", "induction"),
                       ("previous", "atZero"), ("base", "step"), ("step", "base")):
        bad(key, val(key)+16, word(val(other)+16), core=True)
    # Replacing a proof with a well-scoped variable of a different type
    # must not permit the zero case on a neutral or a successor term.
    def final_body(key):
        slot = val(key)+16
        while word(word(slot)) >> 56 == 6:
            slot = word(slot)+24
        require(word(word(slot)) >> 56 == 0, "expected variable", key)
        return slot

    for key, wrong in (("blocked", "atZero"), ("blocked", "previous"),
                       ("previous", "atZero"), ("twice", "atZero"), ("neutral", "atZero")):
        bad(key, final_body(key), word(final_body(wrong)), core=True)

    for name, other, key in (("Count", "Twin", "induction"), ("Twin", "Count", "parallel")):
        ty, rec = val(name), val(name+".rec")
        bad(key, ty+16, 3)
        bad(key, ty+24, 3)
        for off in (32, 40):
            bad(key, ty+off, word(val(other)+off))
        bad(key, ty+48, 3)
        for off in range(56, 63 if split else 59):
            bad(key, ty+off, 1 ^ (word(ty+56) >> (8*(off-56)) & 255), 1)
        bad(key, ty+56, 2, 1)
        bad(key, cv(name)+16, word(cv(name+".rec")+16))
        bad(key, cv(name)+24, word(cv(name+".zero")+24))
        pair = word(ty+40)
        bad(key, pair+16, 1)
        bad(key, word(pair+16)+8, word(pair+8))
        for i, ctor in enumerate((".zero", ".succ")):
            label = name+ctor
            x = val(label)
            bad(key, x+16, word(cv(other)+8))
            bad(key, x+24, 1 if i else 3)
            bad(key, x+32, 3)
            bad(key, x+40, 1 if i else 3)
            bad(key, x+48, 1, 1)
            bad(key, cv(label)+16, word(cv(name+".rec")+16))
            bad(key, cv(label)+24, word(cv(other+ctor)+24))
        for off in (16, 24):
            bad(key, word(cv(name+".succ")+24)+off, word(cv(other+".zero")+24))
        bad(key, rec+16, word(val(other+".rec")+16))
        bad(key, cv(name+".rec")+16, 1)
        for off, value in ((24, 3), (32, 3), (40, 1), (48, 3)):
            bad(key, rec+off, value)
        for off in (64, 65):
            bad(key, rec+off, 1, 1)
        bad(key, cv(name+".rec")+24, word(cv(other+".rec")+24))
        rules = word(rec+56)
        left, right = word(rules+8), word(word(rules+16)+8)
        bad(key, rec+56, 1)
        bad(key, rules+8, right)
        bad(key, word(rules+16)+16, rules)
        for row, wrong in ((left, right), (right, left)):
            bad(key, row+8, word(wrong+8))
            bad(key, row+16, word(wrong+16))
            bad(key, row+24, word(wrong+24))

        # Inspect the exact body step n (rec M z step n). De Bruijn indices
        # are tagged. Check all arguments and the recursive universe/name.
        rhs = word(right+24)
        for _ in range(4):
            rhs = word(rhs+24)
        head = word(rhs+16)
        for i in range(4):
            arg = word(head+16)
            require(word(arg+8) == 2*i+1, "unexpected recursive argument", i)
            bad(key, head+16, word(cv(name+".zero")+24))
            bad(key, arg+8, 2*((i+1) % 4)+1)
            head = word(head+8)
        bad(key, head+8, word(cv(other+".rec")+8))
        bad(key, head+16, 1)
        bad(key, word(head+16)+16, word(head+16))
        bad(key, word(word(head+16)+8)+8, word(cv(name)+8))
        bad(key, rhs+8, word(rhs+16))
        bad(key, rhs+16, word(rhs+8))


def order_changes(word, val, cv, bad, split):
    for left, right in (("start", "same"), ("same", "start"), ("next", "twice"),
                        ("twice", "start"), ("trans", "lift"), ("toCopy", "viaCopy"),
                        ("dependent", "induct"), ("parallel", "next")):
        bad(left, val(left)+16, word(val(right)+16), core=True)
    extra_levels = word(cv("Count.rec")+16)
    # Explore the trusted telescope once per test target. Change each
    # bound variable, head, and binder/app shape independently.
    def tree(key, node, seen):
        if node in seen:
            return
        seen.add(node)
        tag = word(node) >> 56
        if tag == 0:
            bad(key, node+8, word(node+8)+2)
        elif tag == 3:
            require(word(node+8) == 1, key, node)
            bad(key, node+7, 2, 1)
        elif tag == 4:
            bad(key, node+16, extra_levels)
            # In particular neither another family's successor, an
            # ordinary definition of the right type, nor a self-reference
            # can replace a validated constant.
            bad(key, node+8, word(cv("NoStep")+8))
            if word(node+8) == word(cv("Count.next")+8):
                for name in ("Count.zero", "Twin.after", "aliasNext", "From.more"):
                    bad(key, node+8, word(cv(name)+8))
            if word(node+8) == word(cv("Count")+8):
                for name in ("Twin", "From", "Count.next"):
                    bad(key, node+8, word(cv(name)+8))
        else:
            require(tag in (5, 6, 7), key, tag)
            bad(key, node+7, 6 if tag == 7 else 7, 1)
            for offset in ((8, 16) if tag == 5 else (16, 24)):
                tree(key, word(node+offset), seen)

    for name, other, key in (("From", "Copy", "dependent"), ("Copy", "From", "viaCopy"),
                             ("Other", "Copy", "parallel")):
        seen = set()
        ty, rec = val(name), val(name+".rec")
        for off, value in ((16, 1), (24, 1), (24, 5), (32, word(val(other)+32)),
                           (40, word(val(other)+40)), (48, 3)):
            bad(key, ty+off, value)
        for off in range(56, 63 if split else 59):
            bad(key, ty+off, 1 ^ (word(ty+56) >> (8*(off-56)) & 255), 1)
        bad(key, cv(name)+16, extra_levels)
        tree(key, word(cv(name)+24), seen)
        for off, value in ((16, word(val(other+".rec")+16)), (24, 1), (32, 1),
                           (40, 5), (48, 3), (56, 1 if not split else word(val("Count.rec")+56))):
            bad(key, rec+off, value)
        for off in (64, 65):
            bad(key, rec+off, 1, 1)
        bad(key, cv(name+".rec")+16, extra_levels)
        bad(key, cv(name+".rec")+24, word(cv(other+".rec")+24))
        tree(key, word(cv(name+".rec")+24), seen)
        names, rules = word(ty+40), word(rec+56)
        for i, short in enumerate(("base", "more")):
            label = name+"."+short
            ctor = val(label)
            for off, value in ((16, word(cv(other)+8)), (24, 1 if i else 3),
                               (32, 1), (40, 1 if i else 5), (40, 3)):
                bad(key, ctor+off, value)
            bad(key, ctor+48, 1, 1)
            bad(key, cv(label)+16, extra_levels)
            bad(key, cv(label)+24, word(cv(other+"."+short)+24))
            tree(key, word(cv(label)+24), seen)
            bad(key, names+16, word(ty+40))
            bad(key, names+8, word(cv(name+(".base" if i else ".more"))+8))
            if not i:
                bad(key, names+16, 1)
            names = word(names+16)
            if split:
                require(rules == 1, name)
                continue
            bad(key, rules+16, word(rec+56))
            if not i:
                bad(key, rules+16, 1)
            row = word(rules+8)
            bad(key, row+8, word(cv(other+"."+short)+8))
            bad(key, row+16, 1 if i else 5)
            bad(key, row+16, 3)
            tree(key, word(row+24), seen)
            rules = word(rules+16)


def alternative_changes(word, val, cv, bad, split):
    for a, b in (("west", "center"), ("center", "east"), ("east", "west"),
                 ("pos", "neg"), ("neg", "pos"), ("axis", "shade"), ("signed", "other")):
        # In particular the selected branch proof must not be reused
        # for another branch with a different result.
        bad(a, val(a)+16, word(val(b)+16), core=True)

    def after(node, depth):
        for _ in range(depth):
            node = word(node+24)
        return node

    for name, ctors, other, other_ctor in (
            ("Axis", ("west", "center", "east"), "Shade", "red"),
            ("Shade", ("red", "green", "blue"), "Axis", "west"),
            ("Signed", ("pos", "neg"), "Other", "pos"),
            ("Other", ("pos", "neg"), "Signed", "neg"),
            ("Either", ("left", "right"), "Signed", "pos")):
        key = name.lower()
        ty, rec = val(name), val(name+".rec")
        three = len(ctors) == 3
        for off, value in ((16, 3), (24, 3), (32, word(val(other)+32)),
                           (40, word(val(other)+40)), (48, 3)):
            bad(key, ty+off, value)
        for off in range(56, 63 if split else 59):
            bad(key, ty+off, 1 ^ (word(ty+56) >> (8*(off-56)) & 255), 1)
        bad(key, cv(name)+24, word(cv("Compare")+24))
        bad(key, cv(name)+16, word(cv(name+".rec")+16))
        for off, value in ((16, word(val(other+".rec")+16)), (24, 3),
                           (32, 3), (40, 1), (48, 5 if three else 7), (56, 1)):
            bad(key, rec+off, value)
        for off in (64, 65):
            bad(key, rec+off, 1, 1)
        bad(key, cv(name+".rec")+16, 1)
        bad(key, cv(name+".rec")+24, word(cv(other+".rec")+24))
        names, rules = word(ty+40), word(rec+56)
        first_name, first_rule = names, rules
        rule_rows = []
        for i, short in enumerate(ctors):
            label = name+"."+short
            ctor = val(label)
            for off, value in ((16, word(cv(other)+8)), (24, 1 if i else 3),
                               (32, 3), (40, 3 if three else 1), (40, 5)):
                bad(key, ctor+off, value)
            bad(key, ctor+48, 1, 1)
            bad(key, cv(label)+16, word(cv(name+".rec")+16))
            bad(key, cv(label)+24, word(cv(other+"."+other_ctor)+24))
            # Neither list may be truncated, cyclic or repeat a member.
            bad(key, names+16, first_name)
            bad(key, rules+16, first_rule)
            if i:
                bad(key, names+8, word(first_name+8))
                bad(key, rules+8, word(first_rule+8))
            if i+1 < len(ctors):
                bad(key, names+16, 1)
                bad(key, rules+16, 1)
            row = word(rules+8)
            rule_rows.append(row)
            bad(key, row+8, word(cv(other+"."+other_ctor)+8))
            bad(key, row+16, 3 if three else 1)
            bad(key, row+16, 5)
            # All saved right sides have four lambdas. The enumeration
            # returns one of three variables. A payload minor applies a
            # different variable to the only field.
            rhs = word(row+24)
            body = after(rhs, 4)
            if three:
                require(word(body+8) == 5-2*i, key, i)
                bad(key, body+8, 3 if i != 1 else 5)
            else:
                require(word(word(body+8)+8) == 5-2*i, key, i)
                bad(key, body+8, word(body+16))
                bad(key, body+16, word(body+8))
                for field in (word(word(cv(label)+24)+16), word(after(rhs, 3)+16)):
                    # A cyclic reference to an unfinished family is not
                    # a valid external field. Constructor names and extra
                    # universe arguments are not valid field types either.
                    bad(key, field+8, word(cv(name)+8))
                    bad(key, field+8, word(cv("Count.next")+8))
                    bad(key, field+16, word(cv(name+".rec")+16))
            names, rules = word(names+16), word(rules+16)
        for i, row in enumerate(rule_rows):
            other_row = rule_rows[(i+1) % len(rule_rows)]
            bad(key, row+8, word(other_row+8))
            bad(key, row+24, word(other_row+24))
        if not three:
            # Change only the second constructor's field while leaving
            # the common external constant intact.
            domain = word(cv(name+"."+ctors[1])+24)
            foreign = "Signed.pos" if name == "Either" else "Either.left"
            bad(key, domain+16, word(word(cv(foreign)+24)+16))


def branch_changes(word, val, cv, bad, split):
    for key, other in (("lowBeta", "highBeta"), ("highBeta", "lowBeta"),
                       ("signal", "color"), ("inFirst", "parallel"),
                       ("parallel", "inFirst"), ("inFirst", "inSecond")):
        bad(key, val(key)+16, word(val(other)+16), core=True)

    for name, other, key, first, second, alt in (
            ("Signal", "Color", "signal", "low", "high", "red"),
            ("Choice", "Alt", "dependent", "first", "second", "first")):
        bit = name == "Signal"
        ty, rec = val(name), val(name+".rec")
        bad(key, ty+16, 5 if bit else 1)
        bad(key, ty+24, 3)
        for off in (32, 40):
            bad(key, ty+off, word(val(other)+off))
        bad(key, ty+48, 3)
        for off in range(56, 63 if split else 59):
            bad(key, ty+off, 1 ^ (word(ty+56) >> (8*(off-56)) & 255), 1)
        bad(key, cv(name)+24, word(cv("Choice" if bit else "Signal")+24))
        pair = word(ty+40)
        bad(key, pair+16, 1)
        bad(key, word(pair+16)+8, word(pair+8))
        for i, short in enumerate((first, second)):
            label = name+"."+short
            ctor = val(label)
            bad(key, ctor+16, word(cv(other)+8))
            bad(key, ctor+24, 1 if i else 3)
            bad(key, ctor+32, 3)
            bad(key, ctor+40, 3 if bit else 1)
            bad(key, ctor+48, 1, 1)
            bad(key, cv(label)+24, word(cv(other+"."+alt)+24))
        bad(key, rec+16, word(val(other+".rec")+16))
        for off, value in ((24, 3), (32, 3), (40, 1), (48, 3)):
            bad(key, rec+off, value)
        for off in (64, 65):
            bad(key, rec+off, 1, 1)
        bad(key, cv(name+".rec")+24, word(cv(other+".rec")+24))
        rules = word(rec+56)
        if split and not bit:
            require(rules == 1, "unexpected Prop rules")
            bad(key, rec+56, word(val("Signal.rec")+56))
            continue
        a, b = word(rules+8), word(word(rules+16)+8)
        bad(key, rec+56, 1)
        bad(key, rules+8, b)
        for row, wrong in ((a, b), (b, a)):
            bad(key, row+8, word(wrong+8))
            bad(key, row+16, 3 if bit else 1)
            bad(key, row+24, word(wrong+24))

    sort = word(cv("Signal")+24)
    bad("signal", sort+8, 1)
    bad("signal", word(sort+8)+8, word(sort+8))
    bad("signal", cv("Signal.rec")+16, 1)
    bad("inFirst", cv("Choice.first")+24, word(cv("Choice.second")+24))


def witness_changes(word, val, cv, bad, split):
    for key, other in (("make", "alt"), ("alt", "make"), ("make", "pack"),
                       ("pack", "make"), ("preserve", "dep"), ("dep", "preserve")):
        bad(key, val(key)+16, word(val(other)+16), core=True)

    for name, key, other in (("Has", "preserve", "Other"), ("SomeCase", "dep", "Has")):
        inductive, ctor, rec = (val(name+s) for s in ("", ".intro", ".rec"))
        bad(key, inductive+16, 5 if name == "Has" else 3)
        bad(key, inductive+24, 3)
        for off in (32, 40):
            bad(key, inductive+off, word(val(other)+off))
        bad(key, inductive+48, 3)
        for off in range(56, 63 if split else 59):
            bad(key, inductive+off, 0 if split and off == 58 else 1, 1)
        for suffix in ("", ".intro", ".rec"):
            bad(key, cv(name+suffix)+16, 1)
        opposite = "Has" if name == "SomeCase" else "SomeCase"
        for suffix in ("", ".intro", ".rec"):
            bad(key, cv(name+suffix)+24, word(cv(opposite+suffix)+24))
        bad(key, ctor+16, word(cv(other)+8))
        bad(key, ctor+24, 3)
        bad(key, ctor+32, 1)
        bad(key, ctor+40, 1)
        bad(key, ctor+48, 1, 1)
        bad(key, rec+16, word(val(other+".rec")+16))
        for off, value in ((24, 1), (32, 3), (40, 1), (48, 1)):
            bad(key, rec+off, value)
        for off in (64, 65):
            bad(key, rec+off, 1, 1)
        rules = word(rec+56)
        if split:
            require(rules == 1, "unexpected witness rules")
            bad(key, rec+56, word(inductive+40))
        else:
            rule = word(rules+8)
            bad(key, rec+56, 1)
            bad(key, rule+8, word(cv(other+".intro")+8))
            bad(key, rule+16, 1)
            other_rule = word(word(val(opposite+".rec")+56)+8)
            bad(key, rule+24, word(other_rule+24))
    # Change the dependent proof field p x to a domain of the wrong shape.
    body = word(cv("SomeCase.intro")+24)
    for _ in range(3):
        body = word(body+24)
    bad("pack", body+16, word(cv("Has")+24))


def decision_changes(word, val, cv, bad, split):
    # Neither the constructor, the rule nor the projection of an identically
    # shaped but independently declared type may be substituted here.
    for key, other in (("second", "other"), ("other", "second"), ("cases", "twin"),
                       ("twin", "cases"), ("noBeta", "yesBeta"), ("yesBeta", "noBeta"),
                       ("positive", "negative"), ("depends", "cases")):
        bad(key, val(key)+16, word(val(other)+16), core=True)

    for name, key, other, ctors in (
            ("Choice", "cases", "Twin", ["no", "yes"]),
            ("Answer", "depends", "Other", ["mk"])):
        ty, rec = val(name), val(name+".rec")
        for off, value in ((16, 5), (24, 3), (32, word(val(other)+32)),
                           (40, word(val(other)+40)), (48, 3)):
            bad(key, ty+off, value)
        for off in range(56, 63 if split else 59):
            bad(key, ty+off, 1 ^ (word(ty+56) >> (8*(off-56)) & 255), 1)
        bad(key, cv(name)+24, word(cv("Bit")+24))
        bad(key, cv(name)+16, word(cv(name+".rec")+16))
        for i, short in enumerate(ctors):
            label = name+"."+short
            ctor = val(label)
            bad(key, ctor+16, word(cv(other)+8))
            bad(key, ctor+24, 1 if i else 3)
            bad(key, ctor+32, 1)
            bad(key, ctor+40, 1)
            bad(key, ctor+48, 1, 1)
            bad(key, cv(label)+16, word(cv(name+".rec")+16))
            bad(key, cv(label)+24, word(cv(other+"."+short)+24))
        bad(key, rec+16, word(val(other+".rec")+16))
        for off, value in ((24, 1), (32, 3), (40, 1), (48, 1), (56, 1)):
            bad(key, rec+off, value)
        for off in (64, 65):
            bad(key, rec+off, 1, 1)
        bad(key, cv(name+".rec")+16, 1)
        bad(key, cv(name+".rec")+24, word(cv(other+".rec")+24))
        rules = word(rec+56)
        for short in ctors:
            rule = word(rules+8)
            bad(key, rule+8, word(cv(other+"."+short)+8))
            bad(key, rule+16, 1)
            bad(key, rule+24, word(cv(name)+24))
            rules = word(rules+16)
        require(rules == 1, "unexpected rule tail")

    def body(name):
        return word(word(word(val(name)+16)+24)+24)

    for label in ("Answer.flag", "Answer.valid"):
        proj = body(label)
        bad("second", proj+8, word(cv("Other")+8))
        bad("second", proj+8, word(cv("Choice")+8))
        bad("second", proj+16, 5)
        bad("second", proj+16, 4)
        # A bad definition is unsupported by its caller. A direct theorem
        # with the wrong projection must be rejected by the type checker.
        if label == "Answer.flag":
            bad("second", proj+16, 3)
        else:
            bad("Answer.valid", proj+16, 1, core=True)
    ctor = word(cv("Answer.mk")+24)
    bind = word(ctor+24)
    field = word(bind+16)
    pred = word(word(word(word(bind+24)+16)+8)+8)
    for replacement in ("Answer", "Answer.mk", "Reflect", "undecided", "Bit.low"):
        bad("depends", field+8, word(cv(replacement)+8))
    for replacement in ("Bit", "Opposite", "Answer", "Answer.valid", "undecided"):
        bad("depends", pred+8, word(cv(replacement)+8))
    for key, dependency, other in (("cases", "Opposite", "Reflect"),
                                   ("depends", "Reflect", "Opposite")):
        bad(key, val(dependency)+16, word(val(other)+16))
        bad(key, cv(dependency)+24, word(cv(other)+24))
    # One-parameter choices have exactly two distinct alternatives.
    pair = word(val("Choice")+40)
    bad("cases", pair+16, 1)
    bad("cases", word(pair+16)+8, word(pair+8))
    rules = word(val("Choice.rec")+56)
    bad("cases", rules+16, 1)
    bad("cases", word(rules+8)+24, word(word(word(rules+16)+8)+24))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("checker", type=Path)
    parser.add_argument("--v5", action="store_true", help="use split Lean 4.39 fixtures")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--order", action="store_true", help="test indexed proofs on Peano data")
    modes.add_argument("--alternatives", action="store_true", help="test enumerations and common fields")
    modes.add_argument("--dual", action="store_true", help="test two-parameter, one-field records")
    modes.add_argument("--operation", action="store_true", help="test single-field operations and predicates")
    modes.add_argument("--variant", action="store_true", help="test options, lists and sums")
    modes.add_argument("--peano", action="store_true", help="test zero, successor and induction")
    modes.add_argument("--dependent", action="store_true", help="test dependent pairs and subtypes")
    modes.add_argument("--product", action="store_true", help="test pairs, lifts and structure eta")
    modes.add_argument("--singleton", action="store_true", help="test polymorphic proof records")
    modes.add_argument("--nullary", action="store_true", help="test empty and singleton data")
    modes.add_argument("--witness", action="store_true", help="test one or two witness fields")
    modes.add_argument("--decision", action="store_true", help="test both decision encodings")
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--lean", type=Path, help="path to a copied compiler")
    src.add_argument("--prepared", type=Path)
    parser.add_argument("--leantar", type=Path)
    parser.add_argument("--save", type=Path)
    parser.add_argument("--scratch", type=Path)
    opts = parser.parse_args()
    stems = (ORDER if opts.order else ALTERNATIVES if opts.alternatives else DUAL if opts.dual else
             OPERATION if opts.operation else VARIANT if opts.variant else
             PEANO if opts.peano else DEPENDENT if opts.dependent else
             PRODUCT if opts.product else
             SINGLETON if opts.singleton else
             NULLARY if opts.nullary else
             DECISION if opts.decision else WITNESS if opts.witness else BRANCH)
    if (not opts.lean and (opts.save or opts.leantar)) or (opts.v5 and opts.leantar):
        parser.error("--save needs --lean and --leantar requires a v2 compiler")
    with TemporaryDirectory(dir=opts.scratch) as temp:
        here = Path(temp).resolve()
        if opts.lean:
            folder = opts.save.resolve() if opts.save else here/"prepared"
            compiler = opts.lean.resolve(strict=True)
            if opts.v5:
                prepare(compiler.parent.parent, folder, stems)
            else:
                build(folder, compiler, opts.leantar.resolve() if opts.leantar else None, stems)
        else:
            folder = opts.prepared.resolve()
        verify(opts.checker.resolve(strict=True), folder, here, opts.v5, stems)
