# SPDX-License-Identifier: Apache-2.0
# Independent nodes for the binder-sensitive rules. All cached hashes and
# loose-bvar metadata are zero, including the deliberately captured cases.
name nExists12, Exists
name nExistsProp12, exists_prop
name nAndImp12, and_imp
name nNot12, Not
name nNotFalse12, not_false_iff
name nOrElim12, elim, nOr
cnst exists12, nExists12, uZero
cnst existsBadU12, nExists12, uOne
cnst existsProp12, nExistsProp12
cnst andImp12, nAndImp12
cnst not12, nNot12
cnst notFalse12, nNotFalse12
cnst orElim12, nOrElim12
cnst orElimU12, nOrElim12, uOne

.macro apply2_12 label, fn, a, b
    app \label\()_a, \fn, \a
    app \label, \label\()_a, \b
.endm
.macro apply3_12 label, fn, a, b, c
    apply2_12 \label\()_ab, \fn, \a, \b
    app \label, \label\()_ab, \c
.endm

.macro propContext12 label, tag, body
    binder \label\()_q, \tag, prop, \body
    binder \label, \tag, prop, \label\()_q
.endm

# ∀ P Q : Prop, (∃ _ : P, Q) ↔ P ∧ Q. The existential constant takes
# the carrier first. The named theorem takes Q first and then P.
binder constQ12, 6, b1, b1
binder wrongConstQ12, 6, b1, b2
binder wrongDomain12, 6, b0, b1
apply2_12 expq12, exists12, b1, constQ12
apply2_12 expqU12, existsBadU12, b1, constQ12
apply2_12 captured12, exists12, b1, wrongConstQ12
apply2_12 wrongDom12, exists12, b1, wrongDomain12
apply2_12 pq12, conj, b1, b0
apply2_12 expqIff12, iff, expq12, pq12
apply2_12 badLeafIff12, iff, captured12, pq12
apply2_12 badDomIff12, iff, wrongDom12, pq12
apply2_12 badUnivIff12, iff, expqU12, pq12
apply2_12 existsTermBody12, existsProp12, b0, b1
apply2_12 swappedTermBody12, existsProp12, b1, b0
propContext12 existsGoal12, 7, expqIff12
propContext12 badLeafGoal12, 7, badLeafIff12
propContext12 badDomGoal12, 7, badDomIff12
propContext12 badUnivGoal12, 7, badUnivIff12
propContext12 existsTerm12, 6, existsTermBody12
propContext12 swappedTerm12, 6, swappedTermBody12

# ∀ P Q, (P ∧ Q → Q) ↔ (P → Q → Q). Under the second argument the
# occurrence of Q in the result must cross two additional binders.
binder fromAnd12, 7, pq12, b1
binder fromQ12, 7, b1, b2
binder capturedQ12, 7, b1, b3
binder fromBoth12, 7, b1, fromQ12
binder fromWrong12, 7, b1, capturedQ12
apply2_12 curry12, iff, fromAnd12, fromBoth12
apply2_12 wrongCurry12, iff, fromAnd12, fromWrong12
apply3_12 curryBody12, andImp12, b1, b0, b0
propContext12 curryGoal12, 7, curry12
propContext12 wrongCurryGoal12, 7, wrongCurry12
propContext12 curryTerm12, 6, curryBody12

app notFalseTerm12, not12, falsehood
apply2_12 notFalseGoal12, iff, notFalseTerm12, truth
apply2_12 falseRight12, iff, notFalseTerm12, falsehood

# Given h : True ∨ False, f : True → True, g : False → True, check both
# directional witnesses, the actual disjunction, and the universe list.
binder trueToTrue12, 7, truth, truth
binder falseToTrue12, 7, falsehood, truth
.macro elimContext12 label, tag, body
    binder \label\()_g, \tag, falseToTrue12, \body
    binder \label\()_f, \tag, trueToTrue12, \label\()_g
    binder \label, \tag, orTF, \label\()_f
.endm
.macro elimBody12 label, head, h, f, g
    apply3_12 \label\()_abc, \head, truth, falsehood, truth
    apply3_12 \label, \label\()_abc, \h, \f, \g
.endm
elimBody12 elimGood12, orElim12, b2, b1, b0
elimBody12 elimBadLeft12, orElim12, b2, b0, b0
elimBody12 elimBadRight12, orElim12, b2, b1, b1
elimBody12 elimBadHyp12, orElim12, b1, b1, b0
elimBody12 elimBadU12, orElimU12, b2, b1, b0
elimContext12 elimGoal12, 7, truth
elimContext12 elimTerm12, 6, elimGood12
elimContext12 elimLeftTerm12, 6, elimBadLeft12
elimContext12 elimRightTerm12, 6, elimBadRight12
elimContext12 elimHypTerm12, 6, elimBadHyp12
elimContext12 elimUnivTerm12, 6, elimBadU12
