# SPDX-License-Identifier: Apache-2.0
# Endpoints may reduce. An unchecked third term reducing to the same result
# cannot serve as the raw Eq.refl or Iff.rfl operand.
binder lamId20, 6, prop, b0
binder lamConst20, 6, prop, truth
app betaT20, lamId20, truth
app betaF20, lamId20, falsehood
app illTyped20, lamConst20, ti
app badRefl20, reflProp, illTyped20
app badIffRefl20, iffRfl, illTyped20
apply2_12 betaEq20, eqProp, betaT20, truth
apply2_12 betaBad20, eqProp, betaF20, truth
apply2_12 betaIff20, iff, truth, betaT20
node zetaT20, 56, 4, 8
    .quad P_nil, P_prop, P_truth, P_b0, 0, 0
apply2_12 zetaEq20, eqProp, truth, zetaT20
app cycleBeta20, lamId20, cycleBeta20
apply2_12 cycleEq20, eqProp, cycleBeta20, truth

# (fun z => ∀ _ : Prop, z) P reduces to ∀ _ : Prop, P. In the second
# candidate replacing P by the innermost variable captures the argument.
binder lifted20, 7, prop, b1
binder captured20, 7, prop, b0
binder lamLift20, 6, prop, lifted20
app redex20, lamLift20, b0
apply2_12 openBody20, eqProp, redex20, lifted20
apply2_12 capturedBody20, eqProp, redex20, captured20
binder openGoal20, 7, prop, openBody20
binder capturedGoal20, 7, prop, capturedBody20
app openRefl20, reflProp, redex20
binder openProof20, 6, prop, openRefl20

# forall_const requires a local Nonempty instance with the correct carrier.
name neName20, Nonempty
name allName20, forall_const
cnst neHead20, neName20, uOne
cnst allHead20, allName20, uOne
app neProp20, neHead20, prop
binder forallTrue20, 7, prop, truth
apply2_12 allIff20, iff, forallTrue20, truth
apply3_12 allProof20, allHead20, truth, prop, b0
binder allGoal20, 7, neProp20, allIff20
binder allTerm20, 6, neProp20, allProof20
binder fakeGoal20, 7, truth, allIff20
binder fakeTerm20, 6, truth, allProof20

# Prod.forall uses a two-level universe list for both the type and the pair.
node twoZeros20, 24, 2, 1
    .quad 1, P_uZero
name prodName20, Prod
name pairName20, mk, prodName20
name prodAllName20, forall, prodName20
cnst prodHead20, prodName20, twoZeros20
cnst pairHead20, pairName20, twoZeros20
cnst prodAllHead20, prodAllName20, twoZeros20
cnst prodBadHead20, prodAllName20, uZero
apply2_12 prodProp20, prodHead20, prop, prop
binder predicate20, 7, prodProp20, prop
app predX20, b1, b0
binder prodLhs20, 7, prodProp20, predX20
apply2_12 pairProp20, pairHead20, prop, prop
apply2_12 pairXY20, pairProp20, b1, b0
apply2_12 pairYX20, pairProp20, b0, b1
app predXY20, b2, pairXY20
app predYX20, b2, pairYX20
propContext12 prodRhs20, 7, predXY20
propContext12 prodSwapped20, 7, predYX20
apply2_12 prodIff20, iff, prodLhs20, prodRhs20
apply2_12 prodReversed20, iff, prodLhs20, prodSwapped20
binder prodGoal20, 7, predicate20, prodIff20
binder prodBadGoal20, 7, predicate20, prodReversed20
apply3_12 prodProof20, prodAllHead20, prop, prop, b0
apply3_12 prodBadProof20, prodBadHead20, prop, prop, b0
binder prodTerm20, 6, predicate20, prodProof20
binder prodBadTerm20, 6, predicate20, prodBadProof20
