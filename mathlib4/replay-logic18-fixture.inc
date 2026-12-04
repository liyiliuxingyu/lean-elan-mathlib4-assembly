# SPDX-License-Identifier: Apache-2.0
name symmN18, symm, nIff
cnst symm18, symmN18
cnst symmU18, symmN18, uZero
name andTrueN18, and_true
cnst andTrue18, andTrueN18
cnst andTrueU18, andTrueN18, uOne

# A genuine nested witness for (False ∧ True) ↔ (True ∧ False).
# and_comm supplies the reversed biconditional before symmetry.
apply2_12 reverseGoal18, iff, ftPI11, tf
apply2_12 forwardGoal18, iff, tf, ftPI11
apply3_12 reverse18, symm18, tf, ftPI11, tfCommPI11
apply3_12 twice18, symm18, ftPI11, tf, reverse18
apply3_12 wrongInner18, symm18, tf, ftPI11, ftCommPI11
apply3_12 wrongU18, symmU18, tf, ftPI11, tfCommPI11
apply2_12 partial18, symm18, tf, ftPI11
apply2_12 selfIff18, iff, truth, truth
apply2_12 symmTT18, symm18, truth, truth
app cycle18, symmTT18, cycle18        # exhausted fuel must reject this cycle

# and_true False has the exact type (False ∧ True) = False in Prop.
apply2_12 eqGoal18, eqProp, ftPI11, falsehood
apply2_12 iffGoal18, iff, ftPI11, falsehood
apply3_12 wrongCarrier18, eq1, type0, ftPI11, falsehood
apply2_12 reverseEq18, eqProp, falsehood, ftPI11
app andTrueF18, andTrue18, falsehood
app andTrueT18, andTrue18, truth
app andTrueBadLevel18, andTrueU18, falsehood

name eqIffN18, eq_iff_iff
cnst eqIff18, eqIffN18
apply2_12 eqIffTF18, eqIff18, truth, falsehood
apply2_12 iffTF18, iff, truth, falsehood
apply2_12 eqIffGoal18, iff, eqTF, iffTF18
apply3_12 wrongEqU18, eq0, prop, truth, falsehood
apply3_12 wrongEqCarrier18, eq1, type0, truth, falsehood
apply2_12 malformedEqU18, iff, wrongEqU18, iffTF18
apply2_12 malformedEqCarrier18, iff, wrongEqCarrier18, iffTF18
