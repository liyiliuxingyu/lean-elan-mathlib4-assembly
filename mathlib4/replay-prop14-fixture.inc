# SPDX-License-Identifier: Apache-2.0
# Distinct local proofs h, k : True at Eq.{0}, with no type inference from
# their object addresses. The witness chooses h, k, or an unrelated term.
apply2_12 proofEq14, eqTrue0, b1, b0
apply2_12 proofWrongEq14, eqProp, b1, b0
.macro twoProofs14 label, ctor, body
    binder \label\()_k, \ctor, truth, \body
    binder \label, \ctor, truth, \label\()_k
.endm
twoProofs14 piGoal14, 7, proofEq14
twoProofs14 wrongSortGoal14, 7, proofWrongEq14
app reflLeft14, reflTrue0, b1
app reflRight14, reflTrue0, b0
app reflOther14, reflTrue0, b2
twoProofs14 piLeft14, 6, reflLeft14
twoProofs14 piRight14, 6, reflRight14
twoProofs14 piOther14, 6, reflOther14

name nEqTrue14, eq_true
name nOfTrue14, of_eq_true
name nEqSelf14, eq_self
name nIffSelf14, iff_self
cnst cEqTrue14, nEqTrue14
cnst cOfTrue14, nOfTrue14
cnst cEqSelf14, nEqSelf14, uOne
cnst cIffSelf14, nIffSelf14
apply2_12 eqTrueOK14, cEqTrue14, truth, ti
apply2_12 eqTrueBad14, cEqTrue14, truth, truth
apply2_12 eqSelfOK14, cEqSelf14, prop, truth
apply2_12 ofEqOK14, cOfTrue14, eqTT, eqSelfOK14
apply2_12 ofEqWrong14, cOfTrue14, eqTF, eqSelfOK14
app iffSelfOK14, cIffSelf14, truth
app iffSelfBad14, cIffSelf14, falsehood
apply2_12 ofIffOK14, cOfTrue14, iffTT, iffSelfOK14
apply2_12 ofIffBad14, cOfTrue14, iffTT, iffSelfBad14

# ∀ (α : Type) (f : α → Prop), ... . Beneath x the old f=#0 becomes
# #1. Use a valid but different occurrence as a negative capture control.
name nNotExists14, not_exists
name nClassical14, Classical
name nNotForall14, not_forall, nClassical14
cnst cNotExists14, nNotExists14, uOne
cnst cNotForall14, nNotForall14, uOne
cnst cWrongExists14, nNotExists14, uZero
binder predType14, 7, b0, prop
app fx14, b1, b0
app wrongFx14, b0, b0
app notFx14, not12, fx14
app notWrongFx14, not12, wrongFx14
binder lambdaFx14, 6, b1, fx14
binder lambdaNotFx14, 6, b1, notFx14
binder forallFx14, 7, b1, fx14
binder forallNotFx14, 7, b1, notFx14
binder forallWrongFx14, 7, b1, notWrongFx14
apply2_12 existsFx14, existsBadU12, b1, lambdaFx14
apply2_12 existsNotFx14, existsBadU12, b1, lambdaNotFx14
app negExists14, not12, existsFx14
app negForall14, not12, forallFx14
apply2_12 iffNotEx14, iff, negExists14, forallNotFx14
apply2_12 iffNotAll14, iff, negForall14, existsNotFx14
apply2_12 iffCapture14, iff, negExists14, forallWrongFx14
apply2_12 termNotEx14, cNotExists14, b1, b0
apply2_12 termNotAll14, cNotForall14, b1, b0
apply2_12 termWrongLevel14, cWrongExists14, b1, b0
.macro predicateCtx14 label, ctor, body
    binder \label\()_f, \ctor, predType14, \body
    binder \label, \ctor, type0, \label\()_f
.endm
predicateCtx14 quantExGoal14, 7, iffNotEx14
predicateCtx14 quantAllGoal14, 7, iffNotAll14
predicateCtx14 quantCapture14, 7, iffCapture14
predicateCtx14 quantExProof14, 6, termNotEx14
predicateCtx14 quantAllProof14, 6, termNotAll14
predicateCtx14 quantBadLevel14, 6, termWrongLevel14
