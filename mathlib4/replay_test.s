# SPDX-License-Identifier: Apache-2.0
# Independent serialized expression graphs. Every cached ExprData/Name hash
# is deliberately identical, including across the known-false examples.
.intel_syntax noprefix
.include "olean_layout.inc"
.section .rodata
.balign 8
.equ BASE, 0x7dea00000000
.Limage:
    .zero 96
.equ P_nil, 1                       # boxed zero, anonymous Name or empty list
.macro node label, size, fields, tag
    .balign 8
\label:
    .equ P_\label, BASE + \label - .Limage
    .long 0
    .word \size
    .byte \fields, \tag
.endm
.macro name label, spelling, prefix=nil
    node str_\label, 1, 0, 249
    .quad 2f - 1f, 2f - 1f, 2f - 1f - 1
1:  .asciz "\spelling"
2:  node \label, 32, 2, 1
    .quad P_\prefix, P_str_\label, 0
.endm
.macro cnst label, n, univs=nil
    node \label, 32, 2, 4
    .quad P_\n, P_\univs, 0
.endm
.macro app label, fn, arg
    node \label, 32, 2, 5
    .quad P_\fn, P_\arg, 0
.endm
.macro binder label, tag, dom, body, info=0
    node \label, 48, 3, \tag
    .quad P_nil, P_\dom, P_\body, 0, \info
.endm
.macro var label, index
    node \label, 24, 1, 0
    .quad 2*(\index)+1, 0
.endm

name nTrue, True
name nFalse, False
name nTi, intro, nTrue
name nDot, True.intro                # one component, not the constructor
name nAnd, And
name nAi, intro, nAnd
name nIff, Iff
name nIr, rfl, nIff
name nIr2, refl, nIff
name nIffMp, mp, nIff
name nIffMpr, mpr, nIff
name nOr, Or
name nLeft, inl, nOr
name nRight, inr, nOr
name nElim, elim, nFalse
name nRflAlias, rfl
name nEq, Eq
name nEr, refl, nEq

node lvlOne, 24, 1, 1               # Level.succ Level.zero
    .quad 1, 0
node uZero, 24, 2, 1                # [0]
    .quad 1, 1
node uOne, 24, 2, 1                 # [1]
    .quad P_lvlOne, 1
node uTwoArgs, 24, 2, 1             # [0, 1]
    .quad 1, P_uOne

node prop, 24, 1, 3                 # Expr.sort Level.zero
    .quad 1, 0
node type0, 24, 1, 3
    .quad P_lvlOne, 0
cnst truth, nTrue
cnst falsehood, nFalse
cnst ti, nTi
cnst spoof, nDot
cnst badTu, nTrue, uOne
cnst badTiu, nTi, uOne
cnst conj, nAnd
cnst pair, nAi
cnst iff, nIff
cnst iffRfl, nIr
cnst iffRefl, nIr2
cnst iffMp, nIffMp
cnst iffMpr, nIffMpr
cnst disj, nOr
cnst inl, nLeft
cnst inr, nRight
cnst absurd0, nElim, uZero
cnst absurd1, nElim, uOne
cnst absurdNone, nElim
cnst rflAlias, nRflAlias, uOne
cnst eq1, nEq, uOne
cnst refl1, nEr, uOne
cnst refl0, nEr, uZero
cnst eq0, nEq, uZero
cnst eqBad, nEq, uTwoArgs
cnst reflBad, nEr, uTwoArgs
var b0, 0
var b1, 1
var b2, 2
var b3, 3
var b4, 4

# And and Iff with nested constructors, arguments and arity mutations.
app andT, conj, truth
app tt, andT, truth
app tf, andT, falsehood
app pairT, pair, truth
app pairTT, pairT, truth
app pairTTi, pairTT, ti
app ttProof, pairTTi, ti
app extraProof, ttProof, ti
app nested, andT, tt
app pairNested, pairT, tt
app pairNestedLeft, pairNested, ti
app nestedProof, pairNestedLeft, ttProof
app nestedWrongRight, pairNestedLeft, ti
app pairBadLeft, pairNested, ttProof
app nestedWrongLeft, pairBadLeft, ttProof
app extraTrue, ti, ti
app iffT, iff, truth
app iffTT, iffT, truth
app iffTF, iffT, falsehood
app iffOk, iffRfl, truth
app iffOk2, iffRefl, truth
app iffWrongArg, iffRfl, falsehood
app orT, disj, truth
app orTF, orT, falsehood
app orF, disj, falsehood
app orFT, orF, truth
app leftT, inl, truth
app leftTF, leftT, falsehood
app leftProof, leftTF, ti
app rightF, inr, falsehood
app rightFT, rightF, truth
app rightProof, rightFT, ti
app rightT, inr, truth
app rightTF, rightT, falsehood
app wrongRight, rightTF, ti
app leftF, inl, falsehood
app leftFT, leftF, truth
app wrongLeft, leftFT, ti

# ∀ p : Prop, False → p via False.elim.{0} p h. With the same proof
# body also test a True hypothesis and a mismatched motive.
app eliminateP, absurd0, b1
app eliminateH, eliminateP, b0
binder elimBody, 6, falsehood, eliminateH
binder elimProof, 6, prop, elimBody
binder elimGoalBody, 7, falsehood, b1
binder elimGoal, 7, prop, elimGoalBody
binder mistakenGoalBody, 7, truth, b1
binder mistakenGoal, 7, prop, mistakenGoalBody
binder mistakenBody, 6, truth, eliminateH
binder mistakenProof, 6, prop, mistakenBody
app eliminateOther, absurd0, truth
app eliminateOtherH, eliminateOther, b0
binder wrongMotiveBody, 6, falsehood, eliminateOtherH
binder wrongMotive, 6, prop, wrongMotiveBody
app elimSuccP, absurd1, b1
app elimSuccH, elimSuccP, b0
binder wrongUBody, 6, falsehood, elimSuccH
binder wrongElimU, 6, prop, wrongUBody
app elimNilP, absurdNone, b1
app elimNilH, elimNilP, b0
binder nilUBody, 6, falsehood, elimNilH
binder nilElimU, 6, prop, nilUBody

# Eq.{1} Prop True True. Vary the proof universe, carrier, endpoint and
# arity independently. Only the first two arguments belong to Eq.refl.
app eqProp, eq1, prop
app eqPropT, eqProp, truth
app eqTT, eqPropT, truth
app eqTF, eqPropT, falsehood
app reflProp, refl1, prop
app rtt, reflProp, truth
app rflAliasProp, rflAlias, prop
app rflAliasProof, rflAliasProp, truth
app refl0Prop, refl0, prop
app wrongUniverse, refl0Prop, truth
app wrongEndpoint, reflProp, falsehood
app reflTrue, refl1, truth
app wrongCarrier, reflTrue, truth
app badEqProp, eqBad, prop
app badEqT, badEqProp, truth
app badEqTT, badEqT, truth
app badReflProp, reflBad, prop
app badReflTT, badReflProp, truth
# Eq.{0} True True.intro True.intro exercises a genuine Prop carrier.
app eqTrue0, eq0, truth
app eqProofT, eqTrue0, ti
app eqProofTT, eqProofT, ti
app reflTrue0, refl0, truth
app proofRfl, reflTrue0, ti

# ∀ p q : Prop, p → p. h has domain #1 before its own introduction;
# under h it proves #2. Substituting the very same #1 pointer proves q.
binder goodArrow, 7, b1, b2
binder goodQ, 7, prop, goodArrow
binder goodPQ, 7, prop, goodQ
binder wrongArrow, 7, b1, b1
binder wrongQ, 7, prop, wrongArrow
binder wrongPQ, 7, prop, wrongQ
binder returnH, 6, b1, b0
binder lamQ, 6, prop, returnH
binder identityPQ, 6, prop, lamQ
binder wrongDomH, 6, b0, b0
binder wrongDomQ, 6, prop, wrongDomH
binder wrongDomPQ, 6, prop, wrongDomQ
binder openH, 6, b1, b3
binder openQ, 6, prop, openH
binder openPQ, 6, prop, openQ

# Lifting under two further binders must preserve their local references.
# h : ∀ r : Prop, r → p. At its later use, p moves from #3 to #4,
# while r in the inner arrow domain remains #0; #3 would now select q.
binder bodyBefore, 7, b0, b3
binder before, 7, prop, bodyBefore
binder bodyAfter, 7, b0, b4
binder after, 7, prop, bodyAfter
binder liftedH, 7, before, after
binder liftedQ, 7, prop, liftedH
binder liftedPQ, 7, prop, liftedQ
binder capturedH, 7, before, before
binder capturedQ, 7, prop, capturedH
binder capturedPQ, 7, prop, capturedQ
binder termH, 6, before, b0
binder termQ, 6, prop, termH
binder termPQ, 6, prop, termQ

# The domain of h can itself be an application whose open children shift.
app andVar, conj, b1
app andPQ, andVar, b0
app andVar2, conj, b2
app andPQAfter, andVar2, b1
binder appH, 7, andPQ, andPQAfter
binder appQ, 7, prop, appH
binder appPQ, 7, prop, appQ
binder appHLam, 6, andPQ, b0
binder appQLam, 6, prop, appHLam
binder appPQLam, 6, prop, appQLam

# ∀ P Q : Prop, P → (P → Q) → Q. The same bvar #2 in the arrow
# domain and codomain denotes different propositions at different depths.
binder mpFn, 7, b2, b2
binder mpGoalF, 7, mpFn, b2
binder mpGoalA, 7, b1, mpGoalF
binder mpGoalQ, 7, prop, mpGoalA
binder mpGoal, 7, prop, mpGoalQ
app applyFA, b0, b1
binder mpProofF, 6, mpFn, applyFA
binder mpProofA, 6, b1, mpProofF
binder mpProofQ, 6, prop, mpProofA
binder mpProof, 6, prop, mpProofQ
# Change the only available argument to hq : Q, retaining P → Q.
binder mismatchedA, 7, b0, mpGoalF
binder mismatchedQ, 7, prop, mismatchedA
binder mismatched, 7, prop, mismatchedQ
binder badApplyA, 6, b0, mpProofF
binder badApplyQ, 6, prop, badApplyA
binder badApply, 6, prop, badApplyQ
# An implementation that simply matches absolute binder levels can equate
# the function's bound formal argument with the next outer proof binder.
binder dependentFn, 7, b2, b0
binder dependentGoalF, 7, dependentFn, b0
binder dependentGoalA, 7, b1, dependentGoalF
binder dependentGoalQ, 7, prop, dependentGoalA
binder dependentGoal, 7, prop, dependentGoalQ
binder dependentProofF, 6, dependentFn, applyFA
binder dependentProofA, 6, b1, dependentProofF
binder dependentProofQ, 6, prop, dependentProofA
binder dependentProof, 6, prop, dependentProofQ

# ∀ p q : Prop, (p ↔ q) → p → q. The stored type of the iff witness is
# two binders older than the explicit type arguments on Iff.mp.
app iffPBound, iff, b1
app iffPQBound, iffPBound, b0
app forwardP, iffMp, b3
app forwardPQ, forwardP, b2
app forwardWitness, forwardPQ, b1
app forwardProof, forwardWitness, b0
binder forwardA, 7, b2, b2
binder forwardH, 7, iffPQBound, forwardA
binder forwardQ, 7, prop, forwardH
binder forwardGoal, 7, prop, forwardQ
binder forwardLamA, 6, b2, forwardProof
binder forwardLamH, 6, iffPQBound, forwardLamA
binder forwardLamQ, 6, prop, forwardLamH
binder forwardTerm, 6, prop, forwardLamQ
# Supplying h : p ∧ q in place of h : p ↔ q must fail.
binder andH, 7, andPQ, forwardA
binder andQ, 7, prop, andH
binder wrongWitnessGoal, 7, prop, andQ
binder andLamH, 6, andPQ, forwardLamA
binder andLamQ, 6, prop, andLamH
binder wrongWitnessTerm, 6, prop, andLamQ
# The reverse direction uses the right-hand proposition as input.
app reverseF, iffMpr, falsehood
app reverseFT, reverseF, truth
app reverseWitness, reverseFT, b0
app reverseProof, reverseWitness, ti
app iffF, iff, falsehood
app iffFT, iffF, truth
binder reverseGoal, 7, iffFT, falsehood
binder reverseBadGoal, 7, iffFT, truth
binder reverseTerm, 6, iffFT, reverseProof

.include "replay-rules11-eq-fixture.inc"
.include "replay-rules11-logic-fixture.inc"
.include "replay-rules11-iff-init-fixture.inc"
.include "replay-rules12-fixture.inc"
.include "replay-prop14-fixture.inc"
.include "replay-logic18-fixture.inc"
.include "replay-logic20-fixture.inc"
.include "replay-logic21-fixture.inc"
.include "statement11-fixture.inc"
.include "statement18-fixture.inc"
.include "statement20-fixture.inc"
.include "statement21-fixture.inc"

# Closed-proposition boundary and malformed inputs.
binder trueImpliesTrue, 7, truth, truth
binder badBound, 7, truth, b0       # proof of True is not itself a proposition
binder badDomain, 7, type0, truth  # quantification over Type 0
binder badBinderInfo, 7, truth, truth, 4
app overAnd, tt, truth
app cycle, andT, cycle
binder forallProp, 7, prop, b0
app andClosed, conj, forallProp
app leakingContext, andClosed, b0  # the previous sibling's binder is gone
node badBinderName, 48, 3, 7
    .quad P_truth, P_truth, P_truth, 0, 0   # Expr.const in the Name field
node wrongSize, 8, 2, 4           # enough following bytes, wrong header size
    .quad P_nTi, 1, 0

# Generated closed types test maximum work independently of object span. The
# deep chain is linear; the small DAG represents exponentially many visits.
.balign 8
.Lchain:
binder chainFirst, 7, truth, truth
.rept 129
1:  .long 0
    .word 48
    .byte 3, 7
    .quad 1, BASE+truth-.Limage, BASE+1b-48-.Limage, 0, 0
.endr
.equ chainSmall, .Lchain + 48*30
.equ chainLarge, .Lchain + 48*129
.Ldag:
app firstPartial, conj, truth
app dagFirst, firstPartial, truth
.rept 14
1:  .long 0
    .word 32
    .byte 2, 5
    .quad BASE+conj-.Limage, BASE+1b-32-.Limage, 0
2:  .long 0
    .word 32
    .byte 2, 5
    .quad BASE+1b-.Limage, BASE+1b-32-.Limage, 0
.endr
.equ dagSmall, .Ldag + 64*6 + 32
.equ dagLarge, .Ldag + 64*14 + 32
node badExpr, 32, 1, 5             # Expr.app requires two fields
    .quad P_truth, P_ti, 0
node unknownTag, 16, 1, 42
    .quad P_truth
node shortExpr, 32, 2, 4           # truncated at end of mapped bytes
    .quad P_nTrue
.Lend:
.balign 8
.Lview:
    .quad .Limage, .Lend-.Limage, BASE
    .zero VIEW_BYTES-24
.Lrelative: .ascii "verified-relative\t"
.equ RELATIVE_BYTES, .-.Lrelative

.text
.globl _start
.type _start,@function
_start:
.macro result verdict, description
    cmp eax, \verdict
    je 8f
    .pushsection .rodata
6:  .ascii "\description\n"
7:
    .popsection
    lea rsi, [rip+6b]
    mov edx, 7b-6b
    jmp .Lfail
8:
.endm
.macro proof goal, term, verdict
    lea rdi, [rip+.Lview]
    mov esi, \goal - .Limage
    mov edx, \term - .Limage
    call mathlib_replay
    result \verdict, "proof \term at \goal expected \verdict"
.endm
.macro closed goal, verdict
    lea rdi, [rip+.Lview]
    mov esi, \goal - .Limage
    call mathlib_replay_closed
    result \verdict, "closed \goal expected \verdict"
.endm
    proof truth, ti, 1
    proof truth, spoof, 0
    proof truth, extraTrue, 0
    proof falsehood, ti, 0
    proof badTu, badTiu, 0
    proof tt, ttProof, 1
    proof nested, nestedProof, 1
    proof nested, nestedWrongRight, 0
    proof nested, nestedWrongLeft, 0
    proof tf, ttProof, 0
    proof tt, pairTTi, 0
    proof tt, extraProof, 0
    proof iffTT, iffOk, 1
    proof iffTT, iffOk2, 1
    proof iffTF, iffOk, 0
    proof iffTT, iffWrongArg, 0
    proof orTF, leftProof, 1
    proof orFT, rightProof, 1
    proof orTF, rightProof, 0
    proof orTF, wrongRight, 0
    proof orFT, wrongLeft, 0
    proof orTF, leftTF, 0
    proof elimGoal, elimProof, 1
    proof mistakenGoal, mistakenProof, 0
    proof elimGoal, wrongMotive, 0
    proof elimGoal, wrongElimU, 0
    proof elimGoal, nilElimU, 0
    proof eqTT, rflAliasProof, 1
    proof eqTF, rflAliasProof, 0
    proof eqTT, rtt, 1
    proof eqProofTT, proofRfl, 1
    proof eqTT, wrongUniverse, 0
    proof eqTF, rtt, 0
    proof eqTT, wrongEndpoint, 0
    proof eqTT, wrongCarrier, 0
    proof eqTT, reflProp, 0
    proof badEqTT, badReflTT, 0
    proof goodPQ, identityPQ, 1
    proof wrongPQ, identityPQ, 0
    proof goodPQ, wrongDomPQ, 0
    proof goodPQ, openPQ, 0
    proof liftedPQ, termPQ, 1
    proof capturedPQ, termPQ, 0
    proof appPQ, appPQLam, 1
    proof forwardGoal, forwardTerm, 1
    proof wrongWitnessGoal, wrongWitnessTerm, 0
    proof reverseGoal, reverseTerm, 1
    proof reverseBadGoal, reverseTerm, 0
    proof mpGoal, mpProof, 1
    proof mismatched, badApply, 0
    proof dependentGoal, dependentProof, 0
    proof truth, b0, 0
    proof truth, badExpr, -1
    proof unknownTag, ti, -1
    proof truth, shortExpr, -1
    proof truth, wrongSize, -1
    proof truth, .Lend, -1
    lea rdi, [rip+.Lview]
    mov rsi, -1
    mov edx, ti-.Limage
    call mathlib_replay
    result -1, "proof with overflowing root offset"

    .include "replay-rules11-eq-cases.inc"
    .include "replay-rules11-logic-cases.inc"
    .include "replay-rules11-iff-init-cases.inc"
    .include "replay-rules12-cases.inc"
    .include "replay-prop14-cases.inc"
    .include "replay-logic18-cases.inc"
    .include "replay-logic20-cases.inc"
    .include "replay-logic21-cases.inc"
    .include "statement11-cases.inc"
    .include "statement18-cases.inc"
    .include "statement20-cases.inc"
    .include "statement21-cases.inc"
    # Eq.refl was replayed, but equality of proofs lies outside the
    # closed propositional grammar. The CLI wrapper must preserve that label.
    lea rdi, [rip+.Lview]
    mov esi, eqProofTT-.Limage
    mov edx, proofRfl-.Limage
    call mathlib_replay_classify
    result 1, "classification of Eq.refl"
    mov eax, ecx
    result RELATIVE_BYTES, "relative TSV label length"
    lea rdi, [rip+.Lrelative]
    mov rsi, rdx
    repe cmpsb
    sete al
    movzx eax, al
    result 1, "relative TSV label"
    closed truth, 1
    closed falsehood, 1
    closed tt, 1
    closed orTF, 1
    closed iffTF, 1
    closed trueImpliesTrue, 1
    closed goodPQ, 1
    closed wrongPQ, 1               # well-formed, though h cannot prove it
    closed liftedPQ, 1
    closed capturedPQ, 1
    closed appPQ, 1
    closed mpGoal, 1
    closed mismatched, 1
    closed dependentGoal, 0
    closed b0, 0
    closed badBound, 0
    closed badDomain, 1
    closed badBinderInfo, 0
    closed prop, 0
    closed eqTT, 1
    closed andT, 0
    closed overAnd, 0
    closed ti, 0
    closed badTu, 0
    closed badExpr, 0
    closed shortExpr, 0
    closed .Lend, 0
    closed cycle, 0
    closed leakingContext, 0
    closed badBinderName, 0
    closed chainSmall, 1
    closed chainLarge, 0
    closed dagSmall, 1
    closed dagLarge, 0
    xor edi, edi
    jmp .Lexit
.Lfail:
    mov edi, 2
    mov eax, 1
    syscall
    mov edi, 1
.Lexit:
    mov eax, 60
    syscall
.size _start,.-_start
.section .note.GNU-stack,"",@progbits
