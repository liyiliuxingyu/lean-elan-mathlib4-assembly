# SPDX-License-Identifier: Apache-2.0
# Independent Lean 4.19 layout for ∀ A B (f : A → B) x, f x = f x.
name stNameU, u
name stNameV, v
name stOtherU, u
node stU, 24, 1, 4
    .quad P_stNameU, 0
node stV, 24, 1, 4
    .quad P_stNameV, 0
node stSU, 24, 1, 1
    .quad P_stU, 0
node stSV, 24, 1, 1
    .quad P_stV, 0
node stAnotherSV, 24, 1, 1          # equal Level value in a different object
    .quad P_stV, 0
node stTypeU, 24, 1, 3
    .quad P_stSU, 0
node stTypeV, 24, 1, 3
    .quad P_stSV, 0
node stMeta, 24, 1, 5
    .quad P_stNameV, 0
node stMetaSort, 24, 1, 3
    .quad P_stMeta, 0
node stCycleLevel, 24, 1, 1
    .quad P_stCycleLevel, 0
node stCycleSort, 24, 1, 3
    .quad P_stCycleLevel, 0

.macro stCons label, head, tail=nil
    node \label, 24, 2, 1
    .quad P_\head, P_\tail
.endm
stCons stOnlyU, stNameU
stCons stOnlyV, stNameV
stCons stBoth, stNameU, stOnlyV
stCons stDuplicate, stOtherU, stBoth
stCons stCyclicList, stNameU, stCyclicList
stCons stBadNameList, truth
stCons stEqLevelV, stAnotherSV
stCons stEqLevelU, stSU
cnst stEqV, nEq, stEqLevelV
cnst stEqU, nEq, stEqLevelU
binder stArrow, 7, b1, b1          # A → B with A,B already bound
app stFx, b1, b0
app stWrongFx, b1, b3              # f A with A itself in term position
.macro stMap label, eq, carrier, lhs, rhs, sortV=stTypeV
    app \label\()_carrier, \eq, \carrier
    app \label\()_lhs, \label\()_carrier, \lhs
    app \label\()_eq, \label\()_lhs, \rhs
    binder \label\()_x, 7, b2, \label\()_eq
    binder \label\()_f, 7, stArrow, \label\()_x
    binder \label\()_b, 7, \sortV, \label\()_f
    binder \label, 7, stTypeU, \label\()_b
.endm
stMap stMapOk, stEqV, b2, stFx, stFx
stMap stWrongLevel, stEqU, b2, stFx, stFx
stMap stWrongLhs, stEqV, b2, b0, stFx
stMap stWrongRhs, stEqV, b2, stFx, b0
stMap stBadApply, stEqV, b2, stWrongFx, stFx
stMap stBadCarrier, stEqV, b3, stFx, stFx
stMap stMetavar, stEqV, b2, stFx, stFx, stMetaSort
stMap stCycle, stEqV, b2, stFx, stFx, stCycleSort

# ∀ A (p : A → Prop) (x : A), p x → p x.
binder stPredicate, 7, b0, prop
app stPx, b1, b0
app stPxLifted, b2, b1
app stProofAsArg, b2, b0
.macro stPred label, conclusion
    binder \label\()_h, 7, stPx, \conclusion
    binder \label\()_x, 7, b1, \label\()_h
    binder \label\()_p, 7, stPredicate, \label\()_x
    binder \label, 7, stTypeU, \label\()_p
.endm
stPred stPredOk, stPxLifted
stPred stPredBad, stProofAsArg

.macro stRecord label, root, params
    node \label\()_constant, 32, 3, 0
        .quad P_nTrue, P_\params, P_\root
    node \label\()_theorem, 32, 3, 0
        .quad P_\label\()_constant, P_ti, 1
    node \label, 16, 1, 2
        .quad P_\label\()_theorem
.endm
stRecord stOkRec, stMapOk, stBoth
stRecord stMissingRec, stMapOk, stOnlyU
stRecord stDupRec, stMapOk, stDuplicate
stRecord stListCycleRec, stMapOk, stCyclicList
stRecord stBadNameRec, stMapOk, stBadNameList
stRecord stBadURec, stWrongLevel, stBoth
stRecord stLeftRec, stWrongLhs, stBoth
stRecord stRightRec, stWrongRhs, stBoth
stRecord stApplyRec, stBadApply, stBoth
stRecord stCarrierRec, stBadCarrier, stBoth
stRecord stMetaRec, stMetavar, stBoth
stRecord stCycleRec, stCycle, stBoth
stRecord stPredRec, stPredOk, stOnlyU
stRecord stPredBadRec, stPredBad, stOnlyU
stRecord stMonoRec, eqTT, nil
