# SPDX-License-Identifier: Apache-2.0
name nPropextPI11, propext
name nCommPI11, and_comm
name nAssocPI11, and_assoc
name nEqCommPI11, eq_comm
name nEqSelfPI11, eq_self_iff_true
name nSpoofPI11, and_comM
cnst extPI11, nPropextPI11
cnst commPI11, nCommPI11
cnst assocPI11, nAssocPI11
cnst ecPI11, nEqCommPI11, uOne
cnst esPI11, nEqSelfPI11, uOne
cnst commBadUPI11, nCommPI11, uZero
cnst ecBadUPI11, nEqCommPI11, uZero
cnst esExtraUPI11, nEqSelfPI11, uTwoArgs
cnst spoofPI11, nSpoofPI11
.macro ap2pi label, head, a, b
    app \label\()_a, \head, \a
    app \label, \label\()_a, \b
.endm
.macro ap3pi label, head, a, b, c
    ap2pi \label\()_ab, \head, \a, \b
    app \label, \label\()_ab, \c
.endm

# The same propext operands appear in both the expected Eq and proof term.
# The nested Iff witness must still supply its own correct substitution.
ap2pi ftPI11, conj, falsehood, truth
ap2pi extCommGoalPI11, eqProp, tf, ftPI11
ap2pi tfCommPI11, commPI11, truth, falsehood
ap2pi ftCommPI11, commPI11, falsehood, truth
ap2pi tfCommBadUPI11, commBadUPI11, truth, falsehood
ap2pi tfSpoofPI11, spoofPI11, truth, falsehood
ap3pi extCommPI11, extPI11, tf, ftPI11, tfCommPI11
ap3pi extBadArgsPI11, extPI11, tf, ftPI11, ftCommPI11
ap3pi extBadUPI11, extPI11, tf, ftPI11, tfCommBadUPI11
ap3pi extSpoofPI11, extPI11, tf, ftPI11, tfSpoofPI11
ap3pi extPartialPI11, extPI11, tf, ftPI11, tfCommPI11_a
ap2pi leftAssocPI11, conj, tf, tt
ap2pi rightTailPI11, conj, falsehood, tt
ap2pi rightAssocPI11, conj, truth, rightTailPI11
ap2pi assocGoalPI11, eqProp, leftAssocPI11, rightAssocPI11
ap3pi assocProofPI11, assocPI11, truth, falsehood, tt
ap3pi assocWrongCPI11, assocPI11, truth, falsehood, truth
ap3pi extAssocPI11, extPI11, leftAssocPI11, rightAssocPI11, assocProofPI11
ap3pi extWrongCPI11, extPI11, leftAssocPI11, rightAssocPI11, assocWrongCPI11
ap2pi wrongAssocGoalPI11, eqProp, leftAssocPI11, leftAssocPI11
ap3pi extAssocWrongSidePI11, extPI11, leftAssocPI11, leftAssocPI11, assocProofPI11

ap3pi eqFTPI11, eq1, prop, falsehood, truth
ap2pi eqCommGoalPI11, eqProp, eqTF, eqFTPI11
ap3pi commEqTFPI11, ecPI11, prop, truth, falsehood
ap3pi commEqBadUPI11, ecBadUPI11, prop, truth, falsehood
ap3pi commEqBadTyPI11, ecPI11, type0, truth, falsehood
ap3pi extEqCommPI11, extPI11, eqTF, eqFTPI11, commEqTFPI11
ap3pi extEqBadUPI11, extPI11, eqTF, eqFTPI11, commEqBadUPI11
ap3pi extEqBadTyPI11, extPI11, eqTF, eqFTPI11, commEqBadTyPI11
ap2pi eqSelfGoalPI11, eqProp, eqTT, truth
ap2pi selfTruthPI11, esPI11, prop, truth
ap2pi selfBadUnivsPI11, esExtraUPI11, prop, truth
ap3pi extEqSelfPI11, extPI11, eqTT, truth, selfTruthPI11
ap3pi extEqExtraUPI11, extPI11, eqTT, truth, selfBadUnivsPI11
ap2pi selfWrongLeftPI11, eqProp, eqTF, truth
ap3pi extNotSelfPI11, extPI11, eqTF, truth, selfTruthPI11
ap2pi selfWrongRightPI11, eqProp, eqTT, falsehood
ap3pi extWrongTruePI11, extPI11, eqTT, falsehood, selfTruthPI11
.purgem ap2pi
.purgem ap3pi
