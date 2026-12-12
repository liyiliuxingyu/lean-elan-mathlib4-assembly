# SPDX-License-Identifier: Apache-2.0
# A local Decidable must decide exactly the proposition under Not.
name decName21, Decidable
name nnName21, not_not, decName21
cnst dec21, decName21
cnst nn21, nnName21
app decTrue21, dec21, truth
app decFalse21, dec21, falsehood
app nt21, not12, truth
app nnt21, not12, nt21
apply2_12 notIff21, iff, nnt21, truth
apply2_12 nnBody21, nn21, truth, b0
apply2_12 nnWrong21, nn21, falsehood, b0
binder nnGoal21, 7, decTrue21, notIff21
binder nnTerm21, 6, decTrue21, nnBody21
binder wrongNnTerm21, 6, decTrue21, nnWrong21
binder badDecGoal21, 7, decFalse21, notIff21
binder badDecTerm21, 6, decFalse21, nnBody21
binder fakeDecGoal21, 7, truth, notIff21
binder fakeDecTerm21, 6, truth, nnBody21

# The derived level max (0+1) (0+1) simplifies to one for Prop × Prop.
# Compare both projections, reject swapped arguments and a false universe.
name fstName21, fst, prodName20
name sndName21, snd, prodName20
name extName21, ext_iff, prodName20
cnst fst21, fstName21, twoZeros20
cnst snd21, sndName21, twoZeros20
cnst ext21, extName21, twoZeros20
cnst wrongExt21, extName21, uTwoArgs
apply3_12 fstX21, fst21, prop, prop, b1
apply3_12 fstY21, fst21, prop, prop, b0
apply3_12 sndX21, snd21, prop, prop, b1
apply3_12 sndY21, snd21, prop, prop, b0
apply2_12 fstEq21, eqProp, fstX21, fstY21
apply2_12 sndEq21, eqProp, sndX21, sndY21
apply2_12 permEq21, eqProp, sndY21, sndX21
apply2_12 extBoth21, conj, fstEq21, sndEq21
apply2_12 extPerm21, conj, fstEq21, permEq21
apply3_12 pairEq21, eq1, prodProp20, b1, b0
apply3_12 badPairEq21, eq0, prodProp20, b1, b0
apply2_12 extIff21, iff, pairEq21, extBoth21
apply2_12 permIff21, iff, pairEq21, extPerm21
apply2_12 badLevelIff21, iff, badPairEq21, extBoth21
apply2_12 extProp21, ext21, prop, prop
apply2_12 wrongExtProp21, wrongExt21, prop, prop
apply2_12 extProof21, extProp21, b1, b0
apply2_12 swappedProof21, extProp21, b0, b1
apply2_12 wrongExtProof21, wrongExtProp21, b1, b0
.macro pairContext21 label, tag, body
    binder \label\()_y, \tag, prodProp20, \body
    binder \label, \tag, prodProp20, \label\()_y
.endm
pairContext21 extGoal21, 7, extIff21
pairContext21 permGoal21, 7, permIff21
pairContext21 badLevelGoal21, 7, badLevelIff21
pairContext21 extTerm21, 6, extProof21
pairContext21 permTerm21, 6, swappedProof21
pairContext21 badLevelTerm21, 6, wrongExtProof21
.purgem pairContext21

# The only accepted dictionary for List.mem_singleton is List.instMembership.
node level00_21, 24, 2, 1
    .quad 1, P_uZero
name listName21, List
name consName21, cons, listName21
name nilName21, nil, listName21
name instName21, instMembership, listName21
name singletonName21, mem_singleton, listName21
name membershipName21, Membership
name memName21, mem, membershipName21
cnst list21, listName21, uZero
cnst cons21, consName21, uZero
cnst nil21, nilName21, uZero
cnst inst21, instName21, uZero
cnst singleton21, singletonName21, uZero
cnst mem21, memName21, level00_21
cnst memWrong21, memName21, uTwoArgs
cnst membership21, membershipName21, level00_21
app listProp21, list21, prop
app nilProp21, nil21, prop
app instProp21, inst21, prop
apply3_12 singletonF21, cons21, prop, falsehood, nilProp21
apply2_12 instType21, membership21, prop, listProp21
apply3_12 memProp21, mem21, prop, listProp21, instProp21
apply3_12 memLocal21, mem21, prop, listProp21, b0
apply3_12 memBadU21, memWrong21, prop, listProp21, instProp21
apply2_12 memTF21, memProp21, singletonF21, truth
apply2_12 memLocalTF21, memLocal21, singletonF21, truth
apply2_12 memBadUTF21, memBadU21, singletonF21, truth
apply2_12 memGoal21, iff, memTF21, eqTF
apply2_12 memLocalGoal21, iff, memLocalTF21, eqTF
apply2_12 memBadUGoal21, iff, memBadUTF21, eqTF
apply3_12 memProof21, singleton21, prop, truth, falsehood
apply3_12 swappedMem21, singleton21, prop, falsehood, truth
binder memInstGoal21, 7, instType21, memLocalGoal21
binder memInstProof21, 6, instType21, memProof21

# Delta conversion, projection and eta with a fresh variable. The two
# cyclic terms are synthetic and must stop at the resource bound.
apply2_12 selfId21, idType11, prop, truth
apply2_12 idEq21, eqProp, selfId21, truth
apply2_12 falseId21, idType11, prop, falsehood
apply2_12 badIdEq21, eqProp, falseId21, truth
apply2_12 idLoop21, idType11, prop, idLoop21
apply2_12 loopEq21, eqProp, idLoop21, truth
name nSelect21, fst, prodName20
name nOtherSelect21, snd, prodName20
cnst select21, nSelect21, twoZeros20
cnst otherSelect21, nOtherSelect21, twoZeros20
apply2_12 pairPP21, pairHead20, prop, prop
apply2_12 pairTF21, pairPP21, truth, falsehood
apply3_12 fstTF21, select21, prop, prop, pairTF21
apply3_12 sndTF21, otherSelect21, prop, prop, pairTF21
apply3_12 cycleSelect21, select21, prop, prop, cycleSelect21
apply2_12 cyclicEq21, eqProp, cycleSelect21, truth
apply2_12 selectEq21, eqProp, fstTF21, truth
apply2_12 badSelectEq21, eqProp, sndTF21, truth
binder unaryTy21, 7, prop, prop
app argEta21, b1, b0
binder goodEta21, 6, prop, argEta21
app ignore21, b1, truth
binder badEta21, 6, prop, ignore21
app eqUnary21, eq1, unaryTy21
apply2_12 etaBody21, eqUnary21, b0, goodEta21
apply2_12 etaBadBody21, eqUnary21, b0, badEta21
binder etaGoal21, 7, unaryTy21, etaBody21
binder etaWrong21, 7, unaryTy21, etaBadBody21
apply2_12 etaRefl21, refl1, unaryTy21, b0
binder etaProof21, 6, unaryTy21, etaRefl21
name nClassical21, Classical
name nExcluded21, em, nClassical21
cnst excluded21, nExcluded21
app goodEm21, excluded21, truth
app badEm21, excluded21, falsehood
apply2_12 emProp21, disj, truth, nt21
apply2_12 emGoal21, eqProp, emProp21, truth
apply2_12 emProof21, cEqTrue14, emProp21, goodEm21
apply2_12 emOther21, cEqTrue14, emProp21, badEm21
