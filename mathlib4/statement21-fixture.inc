# SPDX-License-Identifier: Apache-2.0
name st21ProdName, Prod
name st21MkName, mk, st21ProdName
cnst st21Prod, st21ProdName, st20Zeros2
cnst st21Mk, st21MkName, st20Zeros2
cnst st21MkShort, st21MkName, uZero
cnst st21MkLong, st21MkName, st20Zeros3
cnst st21MkWrongV, st21MkName, uTwoArgs
stCons st21V, stV
stCons st21UV, stU, st21V
stCons st21VU, stV, st20OneU
cnst st21ProdUV, st21ProdName, st21UV
cnst st21MkUV, st21MkName, st21UV
cnst st21MkVU, st21MkName, st21VU

.macro st21Pair label, mk=st21Mk, beta=st12Bool, one=st12Zero, two=st12Bt
    app \label\()_a, \mk, st12Nat
    app \label\()_b, \label\()_a, \beta
    app \label\()_x, \label\()_b, \one
    app \label\()_y, \label\()_x, \two
    app \label\()_body, b0, \label\()_y
    binder \label, 7, st21PairPred, \label\()_body
.endm
app st21NatProd, st21Prod, st12Nat
app st21NatBool, st21NatProd, st12Bool
binder st21PairPred, 7, st21NatBool, prop
st21Pair st21PairOK
st21Pair st21PairShort, st21MkShort
st21Pair st21PairLong, st21MkLong
st21Pair st21PairWrongV, st21MkWrongV
st21Pair st21PairWrongType, st21Mk, st12Nat, st12Zero, st12Zero
st21Pair st21PairWrongX, st21Mk, st12Bool, st12Bt
st21Pair st21PairWrongY, st21Mk, st12Bool, st12Zero, st12Zero

# ∀ A B (R : Prod A B → Prop) x y, R (Prod.mk x y)
app st21ProdA, st21ProdUV, b1
app st21ProdAB, st21ProdA, b0
binder st21ProdPred, 7, st21ProdAB, prop
.macro st21Poly label, mk
    app \label\()_a, \mk, b4
    app \label\()_b, \label\()_a, b3
    app \label\()_x, \label\()_b, b1
    app \label\()_y, \label\()_x, b0
    app \label\()_body, b2, \label\()_y
    binder \label\()_right, 7, b2, \label\()_body
    binder \label\()_left, 7, b2, \label\()_right
    binder \label\()_pred, 7, st21ProdPred, \label\()_left
    binder \label\()_beta, 7, stTypeV, \label\()_pred
    binder \label, 7, stTypeU, \label\()_beta
    stRecord \label\()_rec, \label, stBoth
.endm
st21Poly st21PolyOK, st21MkUV
st21Poly st21PolyBad, st21MkVU

# ∀ P Q (R : F P → Prop) x y (h : P x), R (@intro Nat P x h).
# P and Q, like x and y, have identical types but distinct binder slots.
var st21B5, 5
var st21B6, 6
name st21Subtype, Subtype
name st21Wrap, mk, st21Subtype
name st21Intro, intro, st18ExistsName
cnst st21Sub, st21Subtype, uOne
cnst st21SubMk, st21Wrap, uOne
cnst st21SubZero, st21Wrap, uZero
cnst st21ExMk, st21Intro, uOne
cnst st21ExHigh, st21Intro, uTwoArgs
app st21SubNat, st21Sub, st12Nat
app st21P2, b2, b0
binder st21Eta2, 6, st12Nat, st21P2
app st21SP, st21SubNat, st21Eta2
app st21EP, st18ExistsNat, st21Eta2
binder st21SubPred, 7, st21SP, prop
binder st21ExPred, 7, st21EP, prop
app st21Px, b4, b1
app st21Qx, b3, b1
app st21Py, b4, b0
app st21P6, st21B6, b0
app st21P6Wrong, st21B6, b2
binder st21Eta6, 6, st12Nat, st21P6
binder st21EtaBad, 6, st12Bool, st21P6
binder st21EtaCapture, 6, st12Nat, st21P6Wrong
binder st21BadInfo, 6, st12Nat, st21P6, 4
.macro st21Family label, f, mk, pred=st21Eta6, x=b2, h=b0, proof=st21Px
    app \label\()_a, \mk, st12Nat
    app \label\()_p, \label\()_a, \pred
    app \label\()_x, \label\()_p, \x
    app \label\()_h, \label\()_x, \h
    app \label\()_body, b3, \label\()_h
    binder \label\()_proof, 7, \proof, \label\()_body
    binder \label\()_right, 7, st12Nat, \label\()_proof
    binder \label\()_left, 7, st12Nat, \label\()_right
    binder \label\()_r, 7, \f, \label\()_left
    binder \label\()_q, 7, st18NatPred, \label\()_r
    binder \label, 7, st18NatPred, \label\()_q
.endm
st21Family st21SubOK, st21SubPred, st21SubMk
st21Family st21ExOK, st21ExPred, st21ExMk
st21Family st21Direct, st21ExPred, st21ExMk, st21B5
st21Family st21ExAsSub, st21SubPred, st21ExMk
st21Family st21SubAsEx, st21ExPred, st21SubMk
st21Family st21WrongPred, st21SubPred, st21SubMk, b4, b2, b0, st21Qx
st21Family st21WrongProof, st21ExPred, st21ExMk, st21B5, b2, b0, st21Qx
st21Family st21WrongWitness, st21SubPred, st21SubMk, st21Eta6, b1
st21Family st21WrongIndex, st21ExPred, st21ExMk, st21Eta6, b2, b0, st21Py
st21Family st21Data, st21ExPred, st21ExMk, st21Eta6, b2, b1
st21Family st21WrongAnnotation, st21SubPred, st21SubMk, st21EtaBad
st21Family st21Capture, st21SubPred, st21SubMk, st21EtaCapture
st21Family st21Meta, st21ExPred, st21ExMk, st21BadInfo
st21Family st21Universe, st21SubPred, st21SubZero
st21Family st21Arity, st21ExPred, st21ExHigh
app st21Use, b1, b0
binder st21Hyp, 7, st18ExistsLocal, st21Use
# The existential under R is stated with the lifted reference to P.
app st21Lifted, st18ExistsNat, b1
binder st21HypLifted, 7, st21Lifted, st21Use
binder st21RDom, 7, st18ExistsLocal, prop
binder st21R, 7, st21RDom, st21HypLifted
binder st21Pass, 7, st18NatPred, st21R
binder st21BadR, 7, st21RDom, st21Hyp
binder st21BadPass, 7, st18NatPred, st21BadR
