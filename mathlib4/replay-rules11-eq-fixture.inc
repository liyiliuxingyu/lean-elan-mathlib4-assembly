# SPDX-License-Identifier: Apache-2.0
# Distinct endpoints True, False and True ∧ True, all with carrier Prop.
name nEqSymm11, symm, nEq
name nEqTrans11, trans, nEq
cnst eqSymm11, nEqSymm11, uOne
cnst eqSymmZero11, nEqSymm11, uZero
cnst eqTrans11, nEqTrans11, uOne
cnst eqTransZero11, nEqTrans11, uZero
.macro eq11 label, carrier, lhs, rhs
    app \label\()_ty, eq1, \carrier
    app \label\()_lhs, \label\()_ty, \lhs
    app \label, \label\()_lhs, \rhs
.endm
.macro symm11 label, head, carrier, lhs, rhs, h
    app \label\()_ty, \head, \carrier
    app \label\()_lhs, \label\()_ty, \lhs
    app \label\()_rhs, \label\()_lhs, \rhs
    app \label, \label\()_rhs, \h
.endm
.macro trans11 label, head, carrier, lhs, mid, rhs, h1, h2
    app \label\()_ty, \head, \carrier
    app \label\()_lhs, \label\()_ty, \lhs
    app \label\()_mid, \label\()_lhs, \mid
    app \label\()_rhs, \label\()_mid, \rhs
    app \label\()_left, \label\()_rhs, \h1
    app \label, \label\()_left, \h2
.endm

eq11 eqFT11, prop, falsehood, truth
eq11 eqFU11, prop, falsehood, tt
eq11 eqTU11, prop, truth, tt
binder symmGoal11, 7, eqTF, eqFT11
symm11 symmH11, eqSymm11, prop, truth, falsehood, b0
binder symmTerm11, 6, eqTF, symmH11
symm11 wrongU11, eqSymmZero11, prop, truth, falsehood, b0
binder symmWrongU11, 6, eqTF, wrongU11
symm11 wrongC11, eqSymm11, type0, truth, falsehood, b0
binder symmWrongTy11, 6, eqTF, wrongC11
symm11 wrongEnd11, eqSymm11, prop, truth, tt, b0
binder symmWrongEnd11, 6, eqTF, wrongEnd11
binder noSymmHyp11, 7, truth, eqFT11
binder badSymmHyp11, 6, truth, symmH11

binder transGoalB11, 7, eqFU11, eqTU11
binder transGoal11, 7, eqTF, transGoalB11
trans11 chain11, eqTrans11, prop, truth, falsehood, tt, b1, b0
binder transTermB11, 6, eqFU11, chain11
binder transTerm11, 6, eqTF, transTermB11
trans11 badRight11, eqTrans11, prop, truth, falsehood, tt, b1, b1
binder badRightB11, 6, eqFU11, badRight11
binder wrongRight11, 6, eqTF, badRightB11
trans11 badLeft11, eqTrans11, prop, truth, falsehood, tt, b0, b0
binder badLeftB11, 6, eqFU11, badLeft11
binder wrongLeft11, 6, eqTF, badLeftB11
trans11 badMiddle11, eqTrans11, prop, truth, truth, tt, b1, b0
binder badMiddleB11, 6, eqFU11, badMiddle11
binder wrongMiddle11, 6, eqTF, badMiddleB11
trans11 transU11, eqTransZero11, prop, truth, falsehood, tt, b1, b0
binder transUB11, 6, eqFU11, transU11
binder wrongTransU11, 6, eqTF, transUB11
binder shortTransB11, 6, eqFU11, chain11_left
binder shortTrans11, 6, eqTF, shortTransB11

# symm (trans hab hbc) and a reflexive edge following a bound hypothesis.
eq11 eqUT11, prop, tt, truth
binder revChainGoalB11, 7, eqFU11, eqUT11
binder revChainGoal11, 7, eqTF, revChainGoalB11
symm11 revChain11, eqSymm11, prop, truth, tt, chain11
binder revTermB11, 6, eqFU11, revChain11
binder revTerm11, 6, eqTF, revTermB11
app reflFalse11, reflProp, falsehood
trans11 reflChain11, eqTrans11, prop, truth, falsehood, falsehood, b0, reflFalse11
binder selfHypGoal11, 7, eqTF, eqTF
binder reflChainTerm11, 6, eqTF, reflChain11
trans11 reflBadChain11, eqTrans11, prop, truth, falsehood, falsehood, b0, rtt
binder reflBadTerm11, 6, eqTF, reflBadChain11

# ∀ p q : Prop, p = q → q = p. The local equality was formed at depth 2.
eq11 eqPQ11, prop, b1, b0
eq11 eqQPAfter11, prop, b1, b2
binder varSymmH11, 7, eqPQ11, eqQPAfter11
binder varSymmQ11, 7, prop, varSymmH11
binder varSymmGoal11, 7, prop, varSymmQ11
symm11 varSymm11, eqSymm11, prop, b2, b1, b0
binder varSymmLamH11, 6, eqPQ11, varSymm11
binder varSymmLamQ11, 6, prop, varSymmLamH11
binder varSymmTerm11, 6, prop, varSymmLamQ11

# ∀ p q, p = q → ∀ s t : Prop, t = s. The explicit endpoint pointers
# equal those in the older binder domain but now refer to s and t.
eq11 capturedTS11, prop, b0, b1
binder capturedT11, 7, prop, capturedTS11
binder capturedS11, 7, prop, capturedT11
binder capturedHyp11, 7, eqPQ11, capturedS11
binder capturedQ11, 7, prop, capturedHyp11
binder capturedGoal11, 7, prop, capturedQ11
symm11 capturedProof11, eqSymm11, prop, b1, b0, b2
binder capturedLamT11, 6, prop, capturedProof11
binder capturedLamS11, 6, prop, capturedLamT11
binder capturedLamHyp11, 6, eqPQ11, capturedLamS11
binder capturedLamQ11, 6, prop, capturedLamHyp11
binder capturedTerm11, 6, prop, capturedLamQ11
.purgem eq11
.purgem symm11
.purgem trans11
