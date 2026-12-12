# SPDX-License-Identifier: Apache-2.0
# An existential over proofs binds an unused slot and shifts older variables.
cnst st20Subsingleton0, st18SubsingletonName, uZero
app st20NonemptyTrue, st18Nonempty0, truth
app st20SubsingletonFalse, st20Subsingleton0, falsehood
app st20NonemptyHigh, st18Nonempty, truth
app st20SubsingletonNat, st20Subsingleton0, st12Nat
.macro st20Exists label, domain, annotation, body, head=st18Exists0, kind=6, info=0
    app \label\()_domain, \head, \domain
    binder \label\()_pred, \kind, \annotation, \body, \info
    app \label, \label\()_domain, \label\()_pred
.endm
st20Exists st20TrueFalse, truth, truth, falsehood
st20Exists st20EqProof, st12NatEq, st12NatEq, truth
st20Exists st20SomeQ, b0, b0, b2
binder st20ForQ, 7, prop, st20SomeQ
binder st20ForPQ, 7, prop, st20ForQ
st20Exists st20NotProp, st12Nat, st12Nat, truth
st20Exists st20Sort, prop, prop, truth
st20Exists st20ProofAsProp, truth, truth, b0
st20Exists st20Outside, truth, truth, b1
st20Exists st20DataBody, truth, truth, st12Zero
st20Exists st20OtherDomain, truth, falsehood, truth
st20Exists st20Forall, truth, truth, truth, st18Exists0, 7
st20Exists st20WrongLevel, truth, truth, truth, st18Exists
st20Exists st20IgnoredShift, b0, b0, b0
binder st20BinderShift, 7, prop, st20IgnoredShift
st20Exists st20BadInfo, truth, truth, truth, st18Exists0, 6, 4

# The binary operations consume their exact class dictionary before either
# operand. Test every supported class and deliberately exchange arguments.
stCons st20Zeros2, nil, uZero
stCons st20Zeros3, nil, st20Zeros2
stCons st20Zeros4, nil, st20Zeros3
stCons st20Mixed, nil, uTwoArgs
stCons st20Us2, stU, st20OneU
stCons st20OneU, stU
stCons st20Us3, stU, st20Us2
name st20AddName, Add
cnst st20AddU, st20AddName, st20OneU
name st20AddNatName, instAddNat
name st20SubNatName, instSubNat
name st20MulNatName, instMulNat
name st20AddIntName, instAdd, st12IntName
cnst st20AddNat, st20AddNatName
cnst st20SubNat, st20SubNatName
cnst st20MulNat, st20MulNatName
cnst st20AddInt, st20AddIntName
name st20LEName, LE
name st20LTName, LT
name st20LeName, le, st20LEName
name st20LtName, lt, st20LTName
name st20InstLeName, instLENat
name st20InstLtName, instLTNat
cnst st20Le, st20LeName, uZero
cnst st20Lt, st20LtName, uZero
cnst st20InstLe, st20InstLeName
cnst st20InstLt, st20InstLtName
app st20LeNat, st20Le, st12Nat
app st20LtNat, st20Lt, st12Nat
app st20LeOK, st20LeNat, st20InstLe
app st20LtOK, st20LtNat, st20InstLt
app st20LeWrong, st20LeNat, st20InstLt
app st20LeZ, st20LeOK, st12Zero
app st20LtZ, st20LtOK, st12Zero
app st20LeBadZ, st20LeWrong, st12Zero
app st20LeGood, st20LeZ, st12Lit1
app st20LtGood, st20LtZ, st12Lit1
app st20LeBad, st20LeBadZ, st12Lit1
app st20LeBool, st20LeZ, st12Bt
name st20IntDictName, instOfNat
cnst st20IntDict, st20IntDictName
app st20IntNumber, st12OfNat0, st12Int
app st20IntOne, st20IntNumber, st12Lit1
app st20IntD1, st20IntDict, st12Lit1
app st20IntLit, st20IntOne, st20IntD1
app st20IntBad, st20IntOne, st12D1
st12Eq st20IntOK, eq1, st12Int, st20IntLit, st12IntZ
st12Eq st20IntWrongDict, eq1, st12Int, st20IntBad, st12IntZ

.macro st20Op label, op, method, instance
    name \label\()_name, \op
    name \label\()_method, \method, \label\()_name
    name \label\()_instance, \instance
    cnst \label, \label\()_method, st20Zeros3
    cnst \label\()_lift, \label\()_instance, uZero
.endm
st20Op st20Plus, HAdd, hAdd, instHAdd
st20Op st20Times, HMul, hMul, instHMul
st20Op st20Minus, HSub, hSub, instHSub
cnst st20PlusHigh, st20Plus_method, st20Mixed
cnst st20PlusShort, st20Plus_method, st20Zeros2
cnst st20PlusLong, st20Plus_method, st20Zeros4
cnst st20PlusU, st20Plus_method, st20Us3
cnst st20LiftU, st20Plus_instance, st20OneU
cnst st20LiftHigh, st20Plus_instance, uOne

.macro st20Binary label, op, lift, dict, ty=st12Nat, second=st12Nat, x=st12Zero, y=st12Lit1, eq=eq1
    app \label\()_a, \op, \ty
    app \label\()_b, \label\()_a, \second
    app \label\()_c, \label\()_b, \ty
    app \label\()_cast, \lift, \ty
    app \label\()_dict, \label\()_cast, \dict
    app \label\()_fn, \label\()_c, \label\()_dict
    app \label\()_x, \label\()_fn, \x
    app \label\()_y, \label\()_x, \y
    st12Eq \label, \eq, \ty, \label\()_y, \x
.endm
st20Binary st20AddOK, st20Plus, st20Plus_lift, st20AddNat
st20Binary st20SubOK, st20Minus, st20Minus_lift, st20SubNat
st20Binary st20MulOK, st20Times, st20Times_lift, st20MulNat
st20Binary st20IntAddOK, st20Plus, st20Plus_lift, st20AddInt, st12Int, st12Int, st20IntLit, st12IntZ
st20Binary st20WrongOp, st20Plus, st20Times_lift, st20MulNat
st20Binary st20WrongClass, st20Plus, st20Plus_lift, st20SubNat
st20Binary st20WrongType, st20Plus, st20Plus_lift, st20AddInt
st20Binary st20WrongArg, st20Plus, st20Plus_lift, st20AddNat, st12Nat, st12Bool
st20Binary st20WrongOperand, st20Plus, st20Plus_lift, st20AddNat, st12Nat, st12Nat, st12Zero, st12Bt
st20Binary st20High, st20PlusHigh, st20Plus_lift, st20AddNat
st20Binary st20Short, st20PlusShort, st20Plus_lift, st20AddNat
st20Binary st20Long, st20PlusLong, st20Plus_lift, st20AddNat
st20Binary st20WrongLift, st20Plus, st20LiftHigh, st20AddNat
# ∀ (A : Type u) [Add A] (x : A), x + x = x (well typed, not asserted true).
app st20AtA, st20AddU, b0
st20Binary st20SumBody, st20PlusU, st20LiftU, b1, b2, b2, b0, b0, stEqU
binder st20SumX, 7, b1, st20SumBody
binder st20SumDict, 7, st20AtA, st20SumX
binder st20Sum, 7, stTypeU, st20SumDict
stRecord st20SumRec, st20Sum, stOnlyU
