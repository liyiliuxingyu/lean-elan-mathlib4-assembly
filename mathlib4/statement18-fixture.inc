# SPDX-License-Identifier: Apache-2.0
# Independent serialized applications of predicates over Sort u.
name st18NeName, Ne
name st18NonemptyName, Nonempty
name st18SubsingletonName, Subsingleton
name st18ExistsName, Exists
name st18FakeName, Nonempty, st12NatName
cnst st18Ne, st18NeName, uOne
cnst st18Ne0, st18NeName, uZero
cnst st18Exists, st18ExistsName, uOne
cnst st18Exists0, st18ExistsName, uZero
cnst st18Nonempty, st18NonemptyName, uOne
cnst st18Nonempty0, st18NonemptyName, uZero
cnst st18Subsingleton, st18SubsingletonName, uOne
cnst st18NoLevel, st18NonemptyName
cnst st18TwoLevels, st18NonemptyName, uTwoArgs
cnst st18Fake, st18FakeName, uOne
app st18NeNat, st18Ne, st12Nat
app st18NeZero, st18NeNat, st12Zero
app st18NeGood, st18NeZero, st12Zero
app st18NeBadRhs, st18NeZero, st12Bt
app st18NeWrongU, st18Ne0, st12Nat
app st18NeWrongU1, st18NeWrongU, st12Zero
app st18NeWrongU2, st18NeWrongU1, st12Zero
app st18NonemptyNat, st18Nonempty, st12Nat
app st18SubsingletonNat, st18Subsingleton, st12Nat
app st18BadU, st18Nonempty0, st12Nat
app st18MissingU, st18NoLevel, st12Nat
app st18TwoU, st18TwoLevels, st12Nat
app st18FakePredicate, st18Fake, st12Nat
app st18BadCarrier, st18Nonempty, st12Zero
app st18ExistsNat, st18Exists, st12Nat
app st18ExistsNat0, st18Exists0, st12Nat
app st18NeBound, st18NeZero, b0
binder st18Body, 6, st12Nat, st18NeBound
binder st18WrongDomain, 6, st12Bool, truth
binder st18WrongBody, 6, st12Nat, b0
binder st18Loose, 6, st12Nat, b1
binder st18Forall, 7, st12Nat, truth
binder st18Malformed, 6, st12Nat, truth, 4
app st18GoodLambda, st18ExistsNat, st18Body
app st18WrongU, st18ExistsNat0, st18Body
app st18BadDomain, st18ExistsNat, st18WrongDomain
app st18BadBody, st18ExistsNat, st18WrongBody
app st18BadScope, st18ExistsNat, st18Loose
app st18BadQuant, st18ExistsNat, st18Forall
app st18BadBinderInfo, st18ExistsNat, st18Malformed
binder st18NatPred, 7, st12Nat, prop
binder st18BoolPred, 7, st12Bool, prop
app st18ExistsLocal, st18ExistsNat, b0
binder st18GoodLocal, 7, st18NatPred, st18ExistsLocal
binder st18BadLocal, 7, st18BoolPred, st18ExistsLocal
app st18ExistsLtZero, st18ExistsNat, st12LtZ
