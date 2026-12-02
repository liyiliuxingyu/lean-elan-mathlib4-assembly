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

# Core data signatures. All Expr/Name caches remain intentionally identical.
name st12NatName, Nat
name st12BoolName, Bool
name st12IntName, Int
name st12ListName, List
name st12OptionName, Option
name st12ZeroName, zero, st12NatName
name st12SuccName, succ, st12NatName
name st12FakeSuccName, Nat.succ
name st12OfName, ofNat, st12IntName
name st12TrueName, true, st12BoolName
name st12AndName, and, st12BoolName
name st12LtName, lt, st12NatName
name st12ListNilName, nil, st12ListName
name st12ListConsName, cons, st12ListName
name st12LengthName, length, st12ListName
name st12NoneName, none, st12OptionName
name st12SomeName, some, st12OptionName
name st12IdName, id
name st12NotName, Not
name st12DecName, Decidable
name st12DecEqName, DecidableEq
name st12OfNatName, OfNat
name st12NumeralName, ofNat, st12OfNatName
name st12InstanceName, instOfNatNat
cnst st12Nat, st12NatName
cnst st12Bool, st12BoolName
cnst st12Int, st12IntName
cnst st12NatU, st12NatName, uZero
cnst st12Zero, st12ZeroName
cnst st12Succ, st12SuccName
cnst st12FakeSucc, st12FakeSuccName
cnst st12Of, st12OfName
cnst st12Bt, st12TrueName
cnst st12And, st12AndName
cnst st12Lt, st12LtName
cnst st12List0, st12ListName, uZero
cnst st12List1, st12ListName, uOne
cnst st12Opt0, st12OptionName, uZero
cnst st12Nil0, st12ListNilName, uZero
cnst st12Cons0, st12ListConsName, uZero
cnst st12Length0, st12LengthName, uZero
cnst st12None0, st12NoneName, uZero
cnst st12Some0, st12SomeName, uZero
cnst st12Id0, st12IdName, uZero
cnst st12Id1, st12IdName, uOne
cnst st12Not, st12NotName
cnst st12Dec, st12DecName
cnst st12DecU, st12DecName, uZero
cnst st12DecEq0, st12DecEqName, uZero
cnst st12DecEq1, st12DecEqName, uOne
cnst st12OfNat0, st12NumeralName, uZero
cnst st12OfNat1, st12NumeralName, uOne
cnst st12NatDict, st12InstanceName

app st12SuccZ, st12Succ, st12Zero
app st12FakeZ, st12FakeSucc, st12Zero
app st12SuccBool, st12Succ, st12Bt
app st12IntZ, st12Of, st12Zero
app st12AndT, st12And, st12Bt
app st12AndTT, st12AndT, st12Bt
app st12AndTZ, st12AndT, st12Zero
app st12LtZ, st12Lt, st12Zero
app st12LtZZ, st12LtZ, st12SuccZ
app st12NegLt, st12Not, st12LtZZ

app st12ListNat, st12List0, st12Nat
app st12BadListNat, st12List1, st12Nat
app st12OptNat, st12Opt0, st12Nat
app st12NilNat, st12Nil0, st12Nat
app st12NilBool, st12Nil0, st12Bool
app st12NoneNat, st12None0, st12Nat
app st12SomeNat, st12Some0, st12Nat
app st12SomeZ, st12SomeNat, st12Zero
app st12ConsNat, st12Cons0, st12Nat
app st12ConsZ, st12ConsNat, st12Zero
app st12ConsZNil, st12ConsZ, st12NilNat
app st12ConsZNone, st12ConsZ, st12NoneNat
app st12ConsT, st12ConsNat, st12Bt
app st12ConsTNil, st12ConsT, st12NilNat
app st12LenNat, st12Length0, st12Nat
app st12Len, st12LenNat, st12ConsZNil
app st12ListOpt, st12List0, st12OptNat
app st12NilOpt, st12Nil0, st12OptNat
app st12IdNat, st12Id1, st12Nat
app st12IdZ, st12IdNat, st12Zero
app st12BadIdNat, st12Id0, st12Nat
app st12BadIdZ, st12BadIdNat, st12Zero

node st12LitVal0, 16, 1, 0
    .quad 1
node st12LitVal1, 16, 1, 0
    .quad 3
node st12Lit0, 24, 1, 9
    .quad P_st12LitVal0, 0
node st12Lit1, 24, 1, 9
    .quad P_st12LitVal1, 0
node st12BadLit, 24, 1, 9
    .quad P_st12Succ, 0
app st12NumN, st12OfNat0, st12Nat
app st12Num1, st12NumN, st12Lit1
app st12D0, st12NatDict, st12Lit0
app st12D1, st12NatDict, st12Lit1
app st12Number, st12Num1, st12D1
app st12WrongIndex, st12Num1, st12D0
app st12WrongDict, st12Num1, st12Zero
app st12NumNU, st12OfNat1, st12Nat
app st12Num1U, st12NumNU, st12Lit1
app st12WrongNumU, st12Num1U, st12D1

.macro st12Eq label, eq, ty, lhs, rhs
    app \label\()_type, \eq, \ty
    app \label\()_left, \label\()_type, \lhs
    app \label, \label\()_left, \rhs
.endm
st12Eq st12NatEq, eq1, st12Nat, st12Len, st12IdZ
st12Eq st12IntEq, eq1, st12Int, st12IntZ, st12IntZ
st12Eq st12BoolEq, eq1, st12Bool, st12AndTT, st12Bt
st12Eq st12BoolBad, eq1, st12Bool, st12AndTZ, st12Bt
st12Eq st12FakeName, eq1, st12Nat, st12FakeZ, st12Zero
st12Eq st12BadSucc, eq1, st12Nat, st12SuccBool, st12Zero
st12Eq st12BadEqLevel, eq0, st12Nat, st12Zero, st12Zero
st12Eq st12BadEqType, eq1, st12NatU, st12Zero, st12Zero
st12Eq st12BadInt, eq1, st12Nat, st12IntZ, st12Zero
st12Eq st12ListEq, eq1, st12ListNat, st12ConsZNil, st12NilNat
st12Eq st12ListBadU, eq1, st12BadListNat, st12NilNat, st12NilNat
st12Eq st12ListBadA, eq1, st12ListNat, st12NilBool, st12NilNat
st12Eq st12ListBadTail, eq1, st12ListNat, st12ConsZNone, st12NilNat
st12Eq st12ListBadHead, eq1, st12ListNat, st12ConsTNil, st12NilNat
st12Eq st12OptionEq, eq1, st12OptNat, st12SomeZ, st12NoneNat
st12Eq st12NestedEq, eq1, st12ListOpt, st12NilOpt, st12NilOpt
st12Eq st12BadIdLevel, eq1, st12Nat, st12BadIdZ, st12Zero
st12Eq st12NumeralEq, eq1, st12Nat, st12Number, st12Lit1
st12Eq st12NumeralIdx, eq1, st12Nat, st12WrongIndex, st12Lit1
st12Eq st12NumeralDict, eq1, st12Nat, st12WrongDict, st12Lit1
st12Eq st12NumeralLevel, eq1, st12Nat, st12WrongNumU, st12Lit1
st12Eq st12NumeralPayload, eq1, st12Nat, st12BadLit, st12Lit1
app st12DecProp, st12Dec, st12NatEq
app st12WrongDec, st12Dec, st12Zero
app st12BadDecU, st12DecU, st12NatEq
app st12DecEqNat, st12DecEq1, st12Nat
app st12BadDecEqNat, st12DecEq0, st12Nat
binder st12DecQuant, 7, st12DecProp, truth
binder st12DecEqQuant, 7, st12DecEqNat, truth
binder st12DecBadP, 7, st12WrongDec, truth
binder st12DecBadU, 7, st12BadDecU, truth
binder st12BadDecEqQ, 7, st12BadDecEqNat, truth
st12Eq st12InstUsed, eq1, st12Nat, b0, b0
binder st12InstAsNat, 7, st12DecProp, st12InstUsed
