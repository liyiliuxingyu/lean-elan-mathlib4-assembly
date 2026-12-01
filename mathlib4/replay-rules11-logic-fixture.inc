# SPDX-License-Identifier: Apache-2.0
name nLeft11, left, nAnd
name nRight11, right, nAnd
name nIi11, intro, nIff
name nId11, id
cnst andLeft11, nLeft11
cnst andRight11, nRight11
cnst iffIntro11, nIi11
cnst idProp11, nId11, uZero
cnst idType11, nId11, uOne

.macro raw_proj label, structure, field, owner
    node \label, 40, 3, 11
    .quad P_\structure, 2*(\field)+1, P_\owner, 0
.endm
raw_proj rawLeft11, nAnd, 0, b0
raw_proj rawRight11, nAnd, 1, b0
raw_proj rawBadField11, nAnd, 2, b0
raw_proj rawBadName11, nIff, 0, b0
raw_proj rawNested11, nAnd, 1, rawRight11
app aLeftT11, andLeft11, truth
app aLeftTF11, aLeftT11, falsehood
app aRightT11, andRight11, truth
app aRightTF11, aRightT11, falsehood
app namedLeft11, aLeftTF11, b0
app namedRight11, aRightTF11, b0
app aLeftTT11, aLeftT11, truth
app forgedOther11, aLeftTT11, b0
binder tfToT11, 7, tf, truth
binder tfToF11, 7, tf, falsehood
binder leftTerm11, 6, tf, namedLeft11
binder rightTerm11, 6, tf, namedRight11
binder badUnused11, 6, tf, forgedOther11
binder rawLeftTerm11, 6, tf, rawLeft11
binder rawRightTerm11, 6, tf, rawRight11
binder badFieldTerm11, 6, tf, rawBadField11
binder badNameTerm11, 6, tf, rawBadName11
binder nestedToT11, 7, nested, truth
binder nestedProjTerm11, 6, nested, rawNested11
binder falseToT11, 7, falsehood, truth
binder notAndTerm11, 6, falsehood, rawLeft11

# Iff.intro (T ∧ F) F and its two directions: x ↦ x.2, h ↦ ⟨trivial,h⟩.
app iffTF11, iff, tf
app iffAndF11, iffTF11, falsehood
app iiTF11, iffIntro11, tf
app iiTFF11, iiTF11, falsehood
app iiForward11, iiTFF11, rawRightTerm11
app pairTF11, pairT, falsehood
app pairTFi11, pairTF11, ti
app pairTFiH11, pairTFi11, b0
binder backward11, 6, falsehood, pairTFiH11
app iiProof11, iiForward11, backward11
app iiWrongBackward11, iiForward11, rawLeftTerm11
app iiBadForward11, iiTFF11, rawLeftTerm11
app iiWrongForward11, iiBadForward11, backward11

# ∀ p q : Prop, (p → q) → (q → p) → (p ↔ q).
binder forwardFn11, 7, b1, b1
binder backwardFn11, 7, b1, b3
app iffP11, iff, b3
app iffPQ11, iffP11, b2
binder iffBA11, 7, backwardFn11, iffPQ11
binder iffAB11, 7, forwardFn11, iffBA11
binder iffQ11, 7, prop, iffAB11
binder iffGoal11, 7, prop, iffQ11
app introP11, iffIntro11, b3
app introPQ11, introP11, b2
app introPQf11, introPQ11, b1
app fromFs11, introPQf11, b0
app sameFn11, introPQf11, b1
binder fromB11, 6, backwardFn11, fromFs11
binder fromA11, 6, forwardFn11, fromB11
binder fromQ11, 6, prop, fromA11
binder fromPQ11, 6, prop, fromQ11
binder sameB11, 6, backwardFn11, sameFn11
binder sameA11, 6, forwardFn11, sameB11
binder sameQ11, 6, prop, sameA11
binder samePQ11, 6, prop, sameQ11
app idTrue11, idProp11, truth
app idTruthProof11, idTrue11, ti
app idWrong11, idType11, truth
app idWrongU11, idWrong11, ti

# @propext A B : (A ↔ B) → Eq.{1} Prop A B. Test independent corruption
# of the axiom's arguments, universe, exact goal universe/carrier and witness.
name nExt11, propext
cnst propExt11, nExt11
cnst propExtBadU11, nExt11, uZero
app extT11, propExt11, truth
app extTT11, extT11, truth
app extTF11, extT11, falsehood
app extTTProof11, extTT11, iffOk
app extTTBadWitness11, extTT11, ti
app extBad1_11, propExtBadU11, truth
app extBad2_11, extBad1_11, truth
app extBadU11, extBad2_11, iffOk
app extAB11, propExt11, tf
app extABF11, extAB11, falsehood
app extIffProof11, extABF11, iiProof11
app extIffBadProof11, extABF11, iiWrongForward11
app eqPropAB11, eqProp, tf
app eqAndF11, eqPropAB11, falsehood
app extTTH11, extTT11, b0
app extTFH11, extTF11, b0
binder iffToEq11, 7, iffTF, eqTF
binder iffToEqBad11, 7, iffTT, eqTF
binder extLocal11, 6, iffTF, extTFH11
binder extLocalBad11, 6, iffTT, extTFH11
app eq0P11, eq0, prop
app eq0PT11, eq0P11, truth
app eq0PTT11, eq0PT11, truth
app eq1Type11, eq1, type0
app eq1TypeT11, eq1Type11, truth
app eq1TypeTT11, eq1TypeT11, truth

# (f : (True ∧ False) → True) (h : True ∧ False) ↦ f h.
binder tfArrow11, 7, tf, truth
binder tfRes11, 7, tf, truth
binder fnFirst11, 7, tfArrow11, tfRes11
binder tfBadRes11, 7, tt, truth
binder fnFirstBad11, 7, tfArrow11, tfBadRes11
app fnOnArg11, b1, b0
binder fnArgTerm11, 6, tf, fnOnArg11
binder fnTerm11, 6, tfArrow11, fnArgTerm11
binder fnArgBad11, 6, tt, fnOnArg11
binder fnBad11, 6, tfArrow11, fnArgBad11
