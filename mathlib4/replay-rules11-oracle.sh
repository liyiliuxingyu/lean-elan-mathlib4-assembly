#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Usage: LEAN=/path/to/lean sh replay-rules11-oracle.sh /path/to/mathlib-olean
# Fresh-check unelaborated candidates in Init and replay the same serialized terms.
set -eu
reader=$1
case "$reader" in /*) ;; *) reader="$PWD/$reader" ;; esac
lean=${LEAN:-lean}
case "$lean" in /*) ;; */*) lean="$PWD/$lean" ;; esac
test "$("$lean" --githash)" = 6caaee842e9495688c1567e78c0e68dbb96942aa
prefix=$("$lean" --print-prefix)
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
trap 'exit 1' HUP INT TERM
cd "$scratch"
cat > Rules.lean <<'LEAN'
import Lean
open Lean

/-- info: 'of_eq_true' does not depend on any axioms -/
#guard_msgs in
#print axioms of_eq_true
/-- info: 'eq_self' depends on axioms: [propext] -/
#guard_msgs in
#print axioms eq_self
/-- info: 'iff_self' depends on axioms: [propext] -/
#guard_msgs in
#print axioms iff_self
/-- info: 'eq_true' depends on axioms: [propext] -/
#guard_msgs in
#print axioms eq_true
/-- info: 'Classical.not_not' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms Classical.not_not
/-- info: 'not_exists' does not depend on any axioms -/
#guard_msgs in
#print axioms not_exists
/-- info: 'Classical.not_forall' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms Classical.not_forall

structure Candidate where
  label : String
  accept : Bool
  type : Expr
  proof : Expr

-- Each domain is written relative to the binders preceding it. The result
-- and body use the whole context. No elaborator inserts implicit arguments.
def candidate (label : String) (accept : Bool) (domains : List Expr)
    (result body : Expr) : Candidate :=
  { label, accept,
    type := domains.foldr (fun d r => mkForall `x .default d r) result,
    proof := domains.foldr (fun d r => mkLambda `x .default d r) body }

abbrev c (n : Name) (us : List Level := []) := mkConst n us
abbrev v := mkBVar
abbrev p := mkSort levelZero
abbrev one := Level.succ levelZero
abbrev eqn (a b : Expr) := mkApp3 (c ``Eq [one]) p a b
abbrev sym (a b h : Expr) := mkApp4 (c ``Eq.symm [one]) p a b h
abbrev chain (a b d h k : Expr) := mkApp6 (c ``Eq.trans [one]) p a b d h k
abbrev conj (a b : Expr) := mkApp2 (c ``And) a b
abbrev iffTy (a b : Expr) := mkApp2 (c ``Iff) a b
abbrev arrow (a b : Expr) := mkForall `x .default a (b.liftLooseBVars 0 1)

def cases : List Candidate := Id.run do
  let t := c ``True
  let f := c ``False
  let g := conj t t
  let eqs := [eqn t f, eqn f g]
  let h := v 1
  let k := v 0
  let trans := chain t f g h k
  -- h : P ∧ Q; beneath h, P=#2, Q=#1, and h=#0.
  let pq := [p, p, conj (v 1) (v 0)]
  let left := mkApp3 (c ``And.left) (v 2) (v 1) k
  let right := mkApp3 (c ``And.right) (v 2) (v 1) k
  -- The arrow binders both use concrete propositions here. In each body
  -- the forward hypothesis is #1 and the reverse is #0.
  let dirs := [arrow t f, arrow f t]
  let mkIff := fun (a b : Expr) => mkApp4 (c ``Iff.intro) t f a b
  let iffSelf := mkApp4 (c ``Iff.intro) (v 0) (v 0)
    (mkLambda `x .default (v 0) (v 0)) (mkLambda `x .default (v 0) (v 0))
  let nested := [p, p, conj (conj (v 1) (v 0)) (v 0)]
  let ext := fun (label : String) (ok : Bool) (a b w : Expr) =>
    candidate label ok [] (eqn a b) (mkApp3 (c ``propext) a b w)
  let tf := conj t f
  let ft := conj f t
  let assocL := conj tf g
  let assocR := conj t (conj f g)
  let assoc := mkApp3 (c ``and_assoc) t f g
  let comm := mkApp2 (c ``and_comm) t f
  let selfEq := mkApp2 (c ``eq_self_iff_true [one]) p t
  return [
    ext "extAndComm" true tf ft comm,
    ext "extAndCommArgs" false tf ft (mkApp2 (c ``and_comm) f t),
    ext "extAndCommU" false tf ft (mkApp2 (c ``and_comm [levelZero]) t f),
    ext "extAndCommPartial" false tf ft comm.appFn!,
    ext "extAndAssoc" true assocL assocR assoc,
    ext "extAndAssocArgs" false assocL assocR (mkApp3 (c ``and_assoc) t f t),
    ext "extAndAssocSide" false assocL assocL assoc,
    ext "extEqComm" true (eqn t f) (eqn f t) (mkApp3 (c ``eq_comm [one]) p t f),
    ext "extEqCommUniverse" false (eqn t f) (eqn f t) (mkApp3 (c ``eq_comm [levelZero]) p t f),
    ext "extEqCommCarrier" false (eqn t f) (eqn f t) (mkApp3 (c ``eq_comm [one]) t t f),
    ext "extEqSelf" true (eqn t t) t selfEq,
    ext "extEqSelfUniCount" false (eqn t t) t (mkApp2 (c ``eq_self_iff_true [one,one]) p t),
    ext "extEqNotSelf" false (eqn t f) t selfEq,
    ext "extEqSelfWrongTrue" false (eqn t t) f selfEq,
    candidate "eqSymm" true [p,p,eqn (v 1) (v 0)] (eqn (v 1) (v 2)) (sym (v 2) (v 1) k),
    candidate "eqSymmCapture" false [p,p,eqn (v 1) (v 0),p,p] (eqn (v 0) (v 1)) (sym (v 1) (v 0) (v 2)),
    candidate "eqSymmUniverse" false [eqn t f] (eqn f t) (mkApp4 (c ``Eq.symm [levelZero]) p t f k),
    candidate "eqTrans" true eqs (eqn t g) trans,
    candidate "eqSymmTrans" true eqs (eqn g t) (sym t g trans),
    candidate "eqTransRefl" true [eqn t f] (eqn t f) (chain t f f k (mkApp2 (c ``Eq.refl [one]) p f)),
    candidate "eqTransLeft" false eqs (eqn t g) (chain t f g k k),
    candidate "eqTransRight" false eqs (eqn t g) (chain t f g h h),
    candidate "eqTransMiddle" false eqs (eqn t g) (chain t t g h k),
    candidate "eqTransPartial" false eqs (eqn t g) trans.appFn!,
    candidate "andLeft" true pq (v 2) left,
    candidate "andRight" true pq (v 1) right,
    candidate "andWrongGoal" false pq (v 1) left,
    candidate "andWrongOwner" false [p,p,v 1] (v 2) left,
    candidate "andWrongExplicit" false pq (v 2) (mkApp3 (c ``And.left) (v 2) (v 2) k),
    candidate "rawNested" true nested (v 1) (.proj ``And 1 (.proj ``And 0 k)),
    candidate "rawWrongField" false nested (v 1) (.proj ``And 0 (.proj ``And 0 k)),
    candidate "rawWrongStruct" false pq (v 2) (.proj ``Iff 0 k),
    candidate "rawFieldOutOfRange" false pq (v 2) (.proj ``And 2 k),
    candidate "iffIntro" true dirs (iffTy t f) (mkIff h k),
    candidate "iffLambda" true [p] (iffTy k k) iffSelf,
    candidate "iffWrongForward" false dirs (iffTy t f) (mkIff k k),
    candidate "iffWrongReverse" false dirs (iffTy t f) (mkIff h h),
    candidate "idProp" true [p,v 0] (v 1) (mkApp2 (c ``id [levelZero]) (v 1) k),
    candidate "idBadUniverse" false [p,v 0] (v 1) (mkApp2 (c ``id [one]) (v 1) k) ]

-- Pinned Init kernel controls. Each case supplies a raw expression, including
-- every implicit type and universe argument. Nothing elaborates the proof.
def cases12 : List Candidate := Id.run do
  let a := v 2
  let b := v 1
  let d := v 0
  let t := c ``True
  let f := c ``False
  let disj := fun x y => mkApp2 (c ``Or) x y
  let neg := fun x => mkApp (c ``Not) x
  let existsP := fun dom body =>
    mkApp2 (c ``Exists [levelZero]) dom (mkLambda `h .default dom body)
  let argExists := mkApp2 (c ``exists_prop) b a -- {b a : Prop}
  let existsBody := existsP a (b.liftLooseBVars 0 1)
  let ext := fun (s : String) (ok : Bool) (x y h : Expr) =>
    candidate s ok [p,p,p] (eqn x y) (mkApp3 (c ``propext) x y h)
  let rules : List (String × Expr × Expr × Expr) := [
    ("existsProp", existsBody, conj a b, argExists),
    ("andImp", arrow (conj a b) d, arrow a (arrow b d), mkApp3 (c ``and_imp) a b d),
    ("notAnd", neg (conj a b), arrow a (neg b), mkApp2 (c ``not_and) a b),
    ("notOr", neg (disj a b), conj (neg a) (neg b), mkApp2 (c ``not_or) a b),
    ("orImp", arrow (disj a b) d, conj (arrow a d) (arrow b d), mkApp3 (c ``or_imp) a b d),
    ("notFalse", neg f, t, c ``not_false_iff),
    ("notTrue", neg t, f, c ``not_true),
    ("andLeftComm", conj a (conj b d), conj b (conj a d), mkApp3 (c ``and_left_comm) a b d),
    ("orComm", disj a b, disj b a, mkApp2 (c ``or_comm) a b),
    ("impSelf", arrow a a, t, mkApp (c ``imp_self) a),
    ("andSelf", conj a a, a, mkApp (c ``and_self_iff) a) ]
  let mut tests := rules.flatMap fun (s,x,y,h) =>
    [ext s true x y h, ext (s ++ "WrongDirection") false y x h]
  -- Swapping the two theorem arguments or confusing inner and outer
  -- de Bruijn indices changes the statement while keeping both sides typed.
  tests := tests ++ [
    ext "existsWrongArgs" false existsBody (conj a b) (mkApp2 (c ``exists_prop) a b),
    ext "existsCaptured" false (existsP a (v 1)) (conj a b) argExists,
    ext "existsWrongDom" false (existsP d (b.liftLooseBVars 0 1)) (conj a b) argExists,
    ext "existsBadLevels" false existsBody (conj a b) (mkApp2 (c ``exists_prop [one]) b a),
    ext "andImpNestedCapture" false (arrow (conj a b) d)
      (mkForall `h .default a (mkForall `h .default (v 2) (v 3)))
      (mkApp3 (c ``and_imp) a b d),
    ext "notOrBadHead" false (neg (disj a b)) (disj (neg a) (neg b)) (mkApp2 (c ``not_or) a b),
    ext "notFalseBadLevels" false (neg f) t (c ``not_false_iff [levelZero]) ]
  let ctx := [p,p,p,disj (v 2) (v 1),arrow (v 3) (v 1),arrow (v 3) (v 2)]
  let elim := fun (head a b result h left right : Expr) => mkApp6 head a b result h left right
  let head := c ``Or.elim
  let body := elim head (v 5) (v 4) (v 3) (v 2) (v 1) (v 0)
  let check := fun s ok term => candidate s ok ctx (v 3) term
  return tests ++ [
    check "orElim" true body,
    check "orElimBadLeft" false (elim head (v 5) (v 4) (v 3) (v 2) (v 0) (v 0)),
    check "orElimBadRight" false (elim head (v 5) (v 4) (v 3) (v 2) (v 1) (v 1)),
    check "orElimBadInput" false (elim head (v 5) (v 4) (v 3) (v 1) (v 1) (v 0)),
    check "orElimBadDisjunct" false (elim head (v 5) (v 3) (v 3) (v 2) (v 1) (v 0)),
    check "orElimBadMotive" false (elim head (v 5) (v 4) (v 4) (v 2) (v 1) (v 0)),
    check "orElimPartial" false body.appFn!,
    check "orElimBadLevels" false (elim (c ``Or.elim [levelZero]) (v 5) (v 4) (v 3) (v 2) (v 1) (v 0)) ]

-- Use distinct free hypotheses at the two endpoints of proof irrelevance.
-- Other positive cases reconstruct the pinned Init constants with every
-- implicit argument present. Each negative is checked by the kernel itself.
def cases14 : List Candidate := Id.run do
  let t := c ``True
  let f := c ``False
  let irrelCtx := [p, v 0, v 1]   -- P : Prop, h : P, k : P
  let irrGoal := mkApp3 (c ``Eq [levelZero]) (v 2) (v 1) (v 0)
  let irr := fun s ok proof => candidate s ok irrelCtx irrGoal proof
  let refl := fun u ty x => mkApp2 (c ``Eq.refl [u]) ty x
  let extract := fun q w => mkApp2 (c ``of_eq_true) q w
  let selfEq := fun x => mkApp2 (c ``eq_self [one]) p x
  let selfIff := fun x => mkApp (c ``iff_self) x
  let selfGoal := eqn t t
  let iffGoal := iffTy t t
  let closed := fun s ok goal proof => candidate s ok [] goal proof
  let byHyp := fun s ok goal proof => candidate s ok [p, v 0] goal proof
  let introTrue := fun q h => mkApp2 (c ``eq_true) q h
  let neg := fun q => mkApp (c ``Not) q
  let doubleNeg := fun q => iffTy (neg (neg q)) q
  return [
    irr "irrelReflLeft" true (refl levelZero (v 2) (v 1)),
    irr "irrelReflRight" true (refl levelZero (v 2) (v 0)),
    irr "irrelHigherUniverse" false (refl one (v 2) (v 1)),
    irr "irrelWrongCarrier" false (refl levelZero t (v 1)),
    irr "irrelEscapedWitness" false (refl levelZero (v 2) (v 3)),
    irr "irrelPartialRefl" false (mkApp (c ``Eq.refl [levelZero]) (v 2)),
    closed "irrelDataEndpoints" false (eqn t f) (refl one p t),
    closed "ofEqTrueEqSelf" true selfGoal (extract selfGoal (selfEq t)),
    closed "ofEqTrueIffSelf" true iffGoal (extract iffGoal (selfIff t)),
    closed "ofEqTrueEqOtherEndpoint" false (eqn t f) (extract (eqn t f) (selfEq t)),
    closed "ofEqTrueEqWrongArg" false selfGoal (extract selfGoal (selfEq f)),
    closed "ofEqTrueEqWrongCarrier" false selfGoal
      (extract selfGoal (mkApp2 (c ``eq_self [levelZero]) t (c ``True.intro))),
    closed "ofEqTrueEqBadLevel" false selfGoal
      (extract selfGoal (mkApp2 (c ``eq_self [levelZero]) p t)),
    closed "ofEqTrueIffWrongArg" false iffGoal (extract iffGoal (selfIff f)),
    closed "ofEqTrueIffOtherEndpoint" false (iffTy t f) (extract (iffTy t f) (selfIff t)),
    closed "ofEqTrueIffBadLevels" false iffGoal (extract iffGoal (mkApp (c ``iff_self [one]) t)),
    closed "ofEqTrueWrongHead" false selfGoal (extract selfGoal (selfIff t)),
    closed "ofEqTrueInnerPartial" false selfGoal (extract selfGoal (mkApp (c ``eq_self [one]) p)),
    closed "ofEqTrueWrongExplicit" false selfGoal (extract (eqn f f) (selfEq f)),
    closed "ofEqTrueBadLevels" false selfGoal (mkApp2 (c ``of_eq_true [one]) selfGoal (selfEq t)),
    closed "ofEqTruePartial" false selfGoal (mkApp (c ``of_eq_true) selfGoal),
    byHyp "eqTrueLocal" true (eqn (v 1) t) (introTrue (v 1) (v 0)),
    byHyp "eqTrueWrongProof" false (eqn (v 1) t) (introTrue (v 1) (c ``True.intro)),
    byHyp "eqTrueFalseRhs" false (eqn (v 1) f) (introTrue (v 1) (v 0)),
    byHyp "eqTrueBadLevels" false (eqn (v 1) t) (mkApp2 (c ``eq_true [one]) (v 1) (v 0)),
    byHyp "eqTrueWrongExplicit" false (eqn (v 1) t) (introTrue t (c ``True.intro)),
    closed "classicalNotNot" true (doubleNeg t) (mkApp (c ``Classical.not_not) t),
    closed "classicalNotNotReverse" false (iffTy t (neg (neg t))) (mkApp (c ``Classical.not_not) t),
    closed "classicalNotNotWrongProp" false (doubleNeg t) (mkApp (c ``Classical.not_not) f),
    closed "classicalNotNotBadLevels" false (doubleNeg t) (mkApp (c ``Classical.not_not [one]) t) ]

-- Under A : Type, a : A, F G : A → Prop, F is #1 and G is #0.
-- Below a quantified x : A, F is #2, a is #3, and x is #0.
def quantCases14 : List Candidate := Id.run do
  let ctx := [mkSort one, v 0, arrow (v 1) p, arrow (v 2) p]
  let carrier := v 3
  let f := v 1
  let g := v 0
  let fx := mkApp (v 2) (v 0)
  let gx := mkApp (v 1) (v 0)
  let fa := mkApp (v 2) (v 3)
  let neg := fun q => mkApp (c ``Not) q
  let existsQ := fun u dom body =>
    mkApp2 (c ``Exists [u]) dom (mkLambda `x .default dom body)
  let allQ := fun dom body => mkForall `x .default dom body
  let check := fun s ok a b witness => candidate s ok ctx (iffTy a b) witness
  let fromNotExists := fun u dom pred => mkApp2 (c ``not_exists [u]) dom pred
  let fromNotAll := fun u dom pred => mkApp2 (c ``Classical.not_forall [u]) dom pred
  let leftE := neg (existsQ one carrier fx)
  let rightE := allQ carrier (neg fx)
  let leftA := neg (allQ carrier fx)
  let rightA := existsQ one carrier (neg fx)
  let witnessE := fromNotExists one carrier f
  let witnessA := fromNotAll one carrier f
  return [
    check "quantNotExists" true leftE rightE witnessE,
    check "quantNotExistsSwapped" false rightE leftE witnessE,
    check "quantNotExistsWrongPred" false leftE rightE (fromNotExists one carrier g),
    check "quantNotExistsWrongCarrier" false leftE rightE (fromNotExists one p f),
    check "quantNotExistsWrongLevel" false leftE rightE (fromNotExists levelZero carrier f),
    check "quantNotExistsCaptured" false leftE (allQ carrier (neg fa)) witnessE,
    check "quantNotExistsWrongBody" false (neg (existsQ one carrier gx)) rightE witnessE,
    check "quantNotForall" true leftA rightA witnessA,
    check "quantNotForallSwapped" false rightA leftA witnessA,
    check "quantNotForallWrongPred" false leftA rightA (fromNotAll one carrier g),
    check "quantNotForallWrongCarrier" false leftA rightA (fromNotAll one p f),
    check "quantNotForallWrongLevel" false leftA rightA (fromNotAll levelZero carrier f),
    check "quantNotForallCaptured" false (neg (allQ carrier fa)) rightA witnessA,
    check "quantNotForallWrongExists" false leftA (existsQ one carrier (neg gx)) witnessA,
    candidate "quantNotForallPropext" true ctx (eqn leftA rightA)
      (mkApp3 (c ``propext) leftA rightA witnessA) ]

-- For each recognized fixed signature, instantiate the actual type in the
-- pinned Init environment. The assembly's signature tables are independent.
def signatureCases18 (env : Environment) : IO (List Candidate) := do
  let names := [``and_congr_right_iff, ``and_congr_left_iff, ``and_iff_left_iff_imp, ``and_iff_right_iff_imp,
    ``iff_self_and, ``iff_and_self, ``iff_def, ``Iff.comm, ``Classical.not_imp, ``Classical.or_iff_not_imp_left,
    ``Classical.or_iff_not_imp_right, ``imp_false, ``true_imp_iff, ``false_imp_iff, ``eq_iff_iff, ``or_self_iff, ``or_assoc, ``or_left_comm, ``iff_comm, ``and_or_left,
    ``or_and_right, ``or_and_left, ``and_or_right, ``and_true, ``true_and, ``and_false,
    ``false_and, ``and_self, ``or_true, ``true_or, ``or_false, ``false_or, ``or_self,
    ``iff_self, ``iff_true, ``true_iff, ``iff_false, ``false_iff, ``false_implies,
    ``true_implies, ``not_false_eq_true, ``not_true_eq_false]
  let t := c ``True
  let f := c ``False
  let props := #[conj t f, iffTy f t, f]
  let mut out := []
  for name in names do
    let some ci := env.find? name | throw <| IO.userError s!"missing {name}"
    let mut ty := ci.type
    let mut args := #[]
    while ty.isForall do
      let some operand := props[args.size]? | throw <| IO.userError s!"unexpected arity: {name}"
      args := args.push operand
      ty := ty.bindingBody!.instantiate1 operand
    let endpoints := ty.getAppRevArgs
    let a := endpoints[1]!
    let b := endpoints[0]!
    let isEq := ty.isAppOf ``Eq
    let original := mkAppN (c name) args
    let test := fun (kind : String) (ok : Bool) (goal proof : Expr) =>
      candidate (name.toString ++ kind) ok [] goal proof
    out := out ++ [
      test "Pinned" true ty original,

      test "Relation" false (if isEq then iffTy a b else eqn a b) original,
      test "Universe" false ty (mkAppN (c name [one]) args)]
    -- Not A unfolds to A → False; reversing imp_false is definitionally
    -- valid and outside this fragment's exact directional match.
    unless name == ``imp_false do
      out := out ++ [test "Swapped" false (if isEq then eqn b a else iffTy b a) original]
    unless args.isEmpty do
      out := out ++ [test "Operand" false ty (mkAppN (c name) (args.set! 0 (conj f t))),
                     test "Partial" false ty original.appFn!]
  return out

def symmCases18 : List Candidate := Id.run do
  let symm := fun a b h => mkApp3 (c ``Iff.symm) a b h
  let ctx := [p, p, iffTy (v 1) (v 0)]
  let a := v 2
  let b := v 1
  let h := v 0
  let reversed := symm a b h
  let localCase := fun label ok goal proof => candidate label ok ctx goal proof
  let t := c ``True
  let f := c ``False
  let g := conj t f
  let k := conj f t
  let comm := mkApp2 (c ``and_comm) t f
  let reverseComm := symm g k comm
  return [
    localCase "symmLocal" true (iffTy b a) reversed,
    localCase "symmTwice" true (iffTy a b) (symm b a reversed),
    localCase "symmWrongEndpoints" false (iffTy a b) reversed,
    localCase "symmWrongWitness" false (iffTy b a) (symm a b (c ``True.intro)),
    localCase "symmSwappedExplicit" false (iffTy b a) (symm b a h),
    localCase "symmBadUniverse" false (iffTy b a) (mkApp3 (c ``Iff.symm [one]) a b h),
    localCase "symmPartial" false (iffTy b a) reversed.appFn!,
    localCase "symmInnerInvalid" false (iffTy a b) (symm b a (symm a b a)),
    candidate "symmInitWitness" true [] (iffTy k g) reverseComm,
    candidate "symmPropext" true [] (eqn k g) (mkApp3 (c ``propext) k g reverseComm),
    candidate "symmBadSource" false [] (iffTy k g) (symm g k (mkApp2 (c ``and_comm) f t))]

-- These quantifier tests read the original theorem signature and substitute all
-- arguments. The source type is kept independent of the assembly shape table.
def quantifiedCases20 (env : Environment) : IO (List Candidate) := do
  let pred := fun n => arrow (v n) p
  let ctx := [mkSort one, mkSort one, pred 1, pred 2, v 3, v 4, p, p,
              mkApp (c ``Nonempty [one]) (v 7), mkApp (c ``Subsingleton [one]) (v 8)]
  let a := v 9
  let f := v 7
  let g := v 6
  let x := v 5
  let y := v 4
  let b := v 3
  let laws : List (Name × Array Expr) := [
    (``ne_comm, #[a,x,y]), (``ne_self_iff_false, #[a,x]),
    (``imp_true_iff, #[a]), (``forall_const, #[b,a,v 1]), (``exists_const, #[b,a,v 1]),
    (``eq_iff_true_of_subsingleton, #[a,v 0,x,y]),
    (``forall_and, #[a,f,g]), (``exists_or, #[a,f,g]),
    (``exists_and_left, #[a,f,b]), (``exists_and_right, #[a,f,b]),
    (``exists_imp, #[a,f,b]), (``exists_eq_left, #[a,f,x]), (``exists_eq_right, #[a,f,x]),
    (``exists_eq_left', #[a,f,x]), (``exists_eq_right', #[a,f,x]),
    (``forall_eq, #[a,f,x]), (``forall_eq', #[a,f,x]), (``forall_eq_or_imp, #[a,f,g,x]),
    (``exists_eq_or_imp, #[a,f,g,x])]
  let mut out := []
  for (name, args) in laws do
    let some ci := env.find? name | throw (IO.userError s!"unknown rule {name}")
    let mut ty := ci.type.instantiateLevelParams ci.levelParams [one]
    for arg in args do
      ty := ty.bindingBody!.instantiate1 arg
    let lhs := ty.appFn!.appArg!
    let rhs := ty.appArg!
    let proof := mkAppN (c name [one]) args
    let check := fun suffix ok goal term =>
      candidate (name.toString ++ suffix) ok ctx goal term
    out := out ++ [
      check "Match" true ty proof,
      check "Lifted" true (eqn lhs rhs) (mkApp3 (c ``propext) lhs rhs proof),
      check "Swap" false (iffTy rhs lhs) proof,
      check "BadLevel" false ty (mkAppN (c name [levelZero]) args),
      check "BadArity" false ty proof.appFn!,
      check "BadFirst" false ty (mkAppN (c name [one]) (args.set! 0 (v 8)))]
    if args.size > 1 then
      let last := args.size - 1
      let other := if args[last]! == x then y else x
      out := out ++ [check "BadLast" false ty (mkAppN (c name [one]) (args.set! last other))]
    if name == ``eq_iff_true_of_subsingleton then
      out := out ++ [check "BadEvidence" false ty (mkAppN (c name [one]) (args.set! 1 (v 1)))]
  for name in [``forall_exists_index, ``Subtype.forall, ``Prod.forall] do
    let some ci := env.find? name | throw (IO.userError s!"unknown rule {name}")
    let product := name == ``Prod.forall
    let levels := if product then [levelZero,levelZero] else [one]
    let carrier := if product then mkApp2 (c ``Prod levels) (v 1) (v 0)
      else mkApp2 (c (if name == ``Subtype.forall then ``Subtype else ``Exists) levels) (v 1)
        (mkLambda `x .default (v 1) (mkApp (v 1) (v 0)))
    let domains := [mkSort one, if product then mkSort one else pred 0, arrow carrier p]
    let args := #[v 2,v 1,v 0]
    let mut ty := ci.type.instantiateLevelParams ci.levelParams levels
    for arg in args do
      ty := ty.bindingBody!.instantiate1 arg
    let lhs := ty.appFn!.appArg!
    let rhs := ty.appArg!
    let proof := mkAppN (c name levels) args
    let check := fun suffix ok goal term =>
      candidate (name.toString ++ suffix) ok domains goal term
    out := out ++ [
      check "Match" true ty proof,
      check "Lifted" true (eqn lhs rhs) (mkApp3 (c ``propext) lhs rhs proof),
      check "Swap" false (iffTy rhs lhs) proof,
      check "BadLevel" false ty (mkAppN (c name (if product then [levelZero,one] else [levelZero])) args),
      check "FewerLevels" false ty (mkAppN (c name levels.tail) args),
      check "MoreLevels" false ty (mkAppN (c name (levelZero :: levels)) args),
      check "BadArity" false ty proof.appFn!,
      check "BadPredicate" false ty (mkAppN (c name levels) (args.set! 2 (v 1)))]
  return out

-- In these tests the endpoints are both kernel-typed. The final two tests
-- deliberately use ill-typed witnesses which reduce to valid endpoints.
def conversionCases20 : List Candidate := Id.run do
  let t := c ``True
  let f := c ``False
  let lam := fun body => mkLambda `z .default p body
  let applied := fun x => mkApp (lam (v 0)) x
  let letTerm := fun val body => mkLet `z p val body
  let witness := fun x => mkApp2 (c ``Eq.refl [one]) p x
  let compareEq := fun label ok ctx l r x => candidate label ok ctx (eqn l r) (witness x)
  let compareIff := fun label ok l r x =>
    candidate label ok [] (iffTy l r) (mkApp (c ``Iff.rfl) x)
  let higher := mkApp (mkLambda `k .default (arrow p p) (mkApp (v 0) t)) (lam (v 0))
  let below := mkForall `q .default p (v 1)
  let under := mkApp (lam below) (v 0)
  let incorrect := mkForall `q .default p (v 0)
  let dependent := mkForall `q .default p (conj (v 1) (v 0))
  let bad := mkApp (lam t) (c ``True.intro)
  return [
    compareEq "betaLeft" true [] (applied t) t (applied t),
    compareEq "betaRight" true [] t (applied t) t,
    compareEq "betaFalse" false [] (applied t) f f,
    compareIff "betaIff" true t (applied t) (applied t),
    compareIff "betaIffWrong" false f (applied t) f,
    compareEq "betaHigher" true [] higher t t,
    compareEq "betaOpen" true [p] under below below,
    compareEq "betaCapture" false [p] under incorrect under,
    compareEq "betaTwoArgs" true [] (mkApp2 (lam (lam (v 1))) t f) t t,
    compareEq "betaTwoArgsSwapped" false [] (mkApp2 (lam (lam (v 1))) f t) t t,
    compareEq "zeta" true [] (letTerm t (v 0)) t t,
    compareEq "zetaWrong" false [] (letTerm f (v 0)) t t,
    compareEq "zetaUnderBinder" true [p] (letTerm (v 0) dependent) dependent dependent,
    compareEq "zetaCapture" false [p] (letTerm (v 0) dependent) (arrow p (conj (v 0) (v 0))) dependent,
    compareEq "zetaBeta" true [] (letTerm t (applied (v 0))) t t,
    compareEq "betaCongr" true [] (conj (applied t) f) (conj t (applied f)) (conj t (applied f)),
    compareEq "betaBadCongr" false [] (conj (applied t) t) (conj t (applied f)) (conj t (applied f)),
    compareEq "badRawOperand" false [] (applied t) t bad,
    compareIff "badRawIffOperand" false (applied t) t bad]

-- These candidates exercise the stored proof, including arguments that
-- elaboration would normally synthesize. All invalid cases reach both readers.
def equalityCases20 : List Candidate := Id.run do
  let t := c ``True
  let f := c ``False
  let nat := c ``Nat
  let eq := mkApp3 (c ``Eq [one]) nat
  let ext := mkApp3 (c ``propext) (conj t f) (conj f t) (mkApp2 (c ``and_comm) t f)
  let swap := fun s ok a b h => candidate s ok [] (eqn (conj f t) (conj t f)) (sym a b h)
  let numeral := fun x y => mkApp3 (c ``OfNat.ofNat [levelZero]) nat (mkRawNatLit x)
                                       (mkApp (c ``instOfNatNat) (mkRawNatLit y))
  let z := numeral 0 0
  let o := numeral 1 1
  let suc := mkApp (c ``Nat.succ) (v 0)
  let no := mkApp (c ``Nat.succ_ne_zero) (v 0)
  let notOne := c ``Nat.one_ne_zero
  let falseEq := fun s ok a b h => candidate s ok [nat] (eqn (eq a b) f)
    (mkApp2 (c ``eq_false) (eq a b) h)
  return [
    candidate "symmPropextBadLevel" false [] (eqn (conj f t) (conj t f))
      (mkApp4 (c ``Eq.symm [levelZero]) p (conj t f) (conj f t) ext),
    candidate "symmPropextBadCarrier" false [] (eqn (conj f t) (conj t f))
      (mkApp4 (c ``Eq.symm [one]) nat (conj t f) (conj f t) ext),
    swap "symmPropext" true (conj t f) (conj f t) ext,
    swap "symmPropextWrong" false (conj f t) (conj t f) ext,
    swap "symmPropextMalformed" false (conj t f) (conj f t)
      (mkApp3 (c ``propext) (conj t f) (conj f t) (mkApp2 (c ``and_comm) t t)),
    falseEq "zeroSucc" true suc z no,
    falseEq "zeroOne" true o z notOne,
    falseEq "zeroSuccWrong" false suc z (mkApp (c ``Nat.succ_ne_zero) z),
    falseEq "zeroOneWrong" false z z notOne,
    falseEq "zeroSuccRhs" false suc o no,
    falseEq "zeroOneRhs" false o o notOne,
    falseEq "zeroTwo" false (numeral 2 2) z notOne,
    falseEq "zeroWrongInstance" false (numeral 1 0) z notOne,
    falseEq "zeroWrongRhsInstance" false suc (numeral 0 1) no,
    falseEq "zeroWrongWitness" false suc z notOne,
    candidate "zeroWrongProofProp" false [nat] (eqn (eq suc z) f)
      (mkApp2 (c ``eq_false) (eq o z) notOne),
    candidate "zeroWrongTerminal" false [nat] (eqn (eq suc z) t)
      (mkApp2 (c ``eq_false) (eq suc z) no)]

-- Keep the declared dependent domains in their original order. Each actual
-- argument is a distinct local variable. This permits counterexamples that
-- replace just one argument, including the decision and relation instances.
def signatures21 (env : Environment) : IO (List Candidate) := do
  let laws := [``gt_iff_lt, ``ge_iff_le, ``ite_eq_left_iff, ``ite_eq_right_iff,
    ``dite_eq_left_iff, ``dite_eq_right_iff, ``funext_iff, ``forall_apply_eq_imp_iff,
    ``forall_apply_eq_imp_iff₂, ``exists_eq_right_right, ``exists_true_left,
    ``exists_prop_of_true, ``Eq.comm, ``Subtype.exists, ``Subtype.ext_iff, ``Prod.exists,
    ``Prod.ext_iff, ``Sum.forall, ``Sum.exists, ``List.mem_cons, ``List.mem_singleton,
    ``List.mem_map, ``List.mem_reverse, ``List.nodup_cons, ``List.forall_mem_cons,
    ``Option.mem_def, ``Option.some_inj, ``Fin.ext_iff, ``Fin.lt_iff_val_lt_val,
    ``Nat.lt_succ_iff, ``Nat.lt_succ, ``Nat.succ_le_succ_iff, ``Nat.succ_lt_succ_iff,
    ``Bool.forall_bool, ``Bool.exists_bool,
    ``Classical.skolem, ``forall_prop_of_true, ``Decidable.not_not, ``or_iff_right_iff_imp,
    ``or_iff_left_iff_imp, ``not_and', ``imp_not_comm, ``and_right_comm,
    ``and_and_and_comm, ``not_and_self_iff, ``nonempty_prop, ``iff_self_or,
    ``iff_iff_implies_and_implies, ``exists_prop', ``Option.forall, ``Option.exists,
    ``List.mem_flatMap, ``List.mem_filter, ``List.pairwise_cons, ``List.pairwise_map,
    ``List.forall_mem_ne, ``List.mem_append, ``List.mem_range, ``List.length_eq_zero_iff,
    ``Fin.lt_def, ``Nat.pos_iff_ne_zero, ``Nat.lt_one_iff, ``Nat.le_zero,
    ``Nat.succ_le, ``Nat.sub_eq_zero_iff_le, ``Nat.mul_eq_zero, ``Nat.lt_add_one_iff,
    ``Nat.add_one_le_iff, ``Nat.add_lt_add_iff_right, ``Nat.add_le_add_iff_right, ``Nat.add_le_add_iff_left]
  let mut out := []
  for name in laws do
    let some ci := env.find? name | throw (IO.userError s!"unknown rule {name}")
    let levels := List.replicate ci.levelParams.length one
    let mut ty := ci.type.instantiateLevelParams ci.levelParams levels
    let mut ctx := []
    while ty.isForall do
      ctx := ctx ++ [ty.bindingDomain!]
      ty := ty.bindingBody!
    let args := ((List.range ctx.length).reverse.map v).toArray
    let lhs := ty.appFn!.appArg!
    let rhs := ty.appArg!
    let proof := mkAppN (c name levels) args
    let check := fun suffix ok goal term =>
      candidate (name.toString ++ "S21" ++ suffix) ok ctx goal term
    out := out ++ [
      check "Direct" true ty proof,
      check "Propext" true (eqn lhs rhs) (mkApp3 (c ``propext) lhs rhs proof),
      check "BadConclusion" false (iffTy lhs (if rhs.isConstOf ``False then c ``True else c ``False)) proof,
      check "MissingArg" false ty proof.appFn!,
      check "ExtraArg" false ty (mkApp proof (v 0)),
      check "ExtraLevel" false ty (mkAppN (c name (levelZero :: levels)) args)]
    for i in [0:args.size] do
      out := out ++ [check s!"BadArg{i}" false ty (mkAppN (c name levels) (args.set! i (c ``False)))]
    for i in [0:levels.length] do
      out := out ++ [check s!"BadLevel{i}" false ty (mkAppN (c name (levels.set i levelZero)) args)]
  return out

-- Kernel comparisons use the stored application with all arguments and
-- levels explicit. A proof of P and one of Not P dispatch to separate tables.
def truthCases21 (env : Environment) : IO (List Candidate) := do
  let positive := [``Classical.em, ``exists_eq, ``exists_apply_eq_apply, ``Fin.is_lt,
    ``Nat.zero_le, ``Nat.le_refl, ``Nat.le_succ, ``Nat.lt_succ_self,
    ``Nat.lt_add_one, ``Nat.zero_lt_succ, ``Nat.le_add_right]
  let negative := [``and_not_self, ``not_and_self, ``exists_false, ``List.not_mem_nil,
    ``Nat.not_lt_zero, ``Nat.lt_irrefl]
  let mut out := []
  for name in positive ++ negative do
    let some ci := env.find? name | throw (IO.userError s!"unknown Init declaration {name}")
    let levels := if ci.levelParams.length == 2 then [one, levelZero]
      else List.replicate ci.levelParams.length one
    let mut ty := ci.type.instantiateLevelParams ci.levelParams levels
    let mut ctx := []
    while ty.isForall do
      ctx := ctx ++ [ty.bindingDomain!]
      ty := ty.bindingBody!
    let args := ((List.range ctx.length).reverse.map v).toArray
    let pos := positive.contains name
    let prop := if pos then ty else ty.appArg!
    let finish := fun b => c (if b then ``True else ``False)
    let wrap := fun b h => mkApp2 (c (if b then ``eq_true else ``eq_false)) prop h
    let proof := mkAppN (c name levels) args
    let goal := eqn prop (finish pos)
    let test := fun suffix ok target term =>
      candidate (name.toString ++ "Truth" ++ suffix) ok ctx target term
    out := out ++ [
      test "Good" true goal (wrap pos proof),
      test "Conclusion" false (eqn prop (finish (!pos))) (wrap pos proof),
      test "Direction" false goal (wrap (!pos) proof),
      test "Missing" false goal (wrap pos proof.appFn!),
      test "Level" false goal (wrap pos (mkAppN (c name (one :: levels)) args))]
    for i in [0:args.size] do
      out := out ++ [test s!"Operand{i}" false goal
        (wrap pos (mkAppN (c name levels) (args.set! i (c ``False))))]
    if levels.length == 2 then
      out := out ++ [test "UniverseOrder" false goal (wrap pos (mkAppN (c name levels.reverse) args))]
  return out

def extraConversion21 : List Candidate := Id.run do
  let t := c ``True
  let f := c ``False
  let neg := c ``Not
  let lam := fun x => mkLambda `x .default p x
  let unary := arrow p p
  let test := fun s ok ctx ty a b =>
    candidate ("Conversion" ++ s) ok ctx (mkApp3 (c ``Eq [one]) ty a b)
      (mkApp2 (c ``Eq.refl [one]) ty a)
  let comp := mkApp3 (c ``Function.comp [one,one,one]) p p p
  let doubleNeg := mkApp2 comp neg neg
  let propId := mkApp (c ``id [one]) p
  let constT := mkApp3 (c ``Function.const [one,one]) p p t
  let rev := mkApp4 (c ``flip [one,one,one]) p p p (c ``And)
  let repeatArg := mkApp2 comp (lam (conj (v 0) (v 0))) neg
  let eta := lam (mkApp (v 1) (v 0))
  let typePair := [levelZero, levelZero]
  let pair := mkApp4 (c ``Prod.mk typePair) p p t f
  let fst := mkApp2 (c ``Prod.fst typePair) p p
  let ret := mkApp3 (c ``Prod.fst typePair) unary p (mkApp4 (c ``Prod.mk typePair) unary p neg f)
  let sub := mkApp4 (c ``Subtype.mk [one]) p (lam t) t (c ``True.intro)
  let val := mkApp3 (c ``Subtype.val [one]) p (lam t) sub
  let mut out := [
    test "Id" true [] p (mkApp propId t) t,
    test "IdBad" false [] p (mkApp propId t) f,
    test "Const" true [] p (mkApp constT f) t,
    test "ConstBad" false [] p (mkApp constT f) f,
    test "Flip" true [] p (mkApp2 rev t f) (conj f t),
    test "FlipBad" false [] p (mkApp2 rev t f) (conj t f),
    test "Compose" true [] p (mkApp doubleNeg t) (mkApp neg (mkApp neg t)),
    test "ComposeBad" false [] p (mkApp doubleNeg t) (mkApp neg t),
    test "SharedThunk" true [] p (mkApp repeatArg t) (conj (mkApp neg t) (mkApp neg t)),
    test "EtaLeft" true [unary] unary eta (v 0),
    test "EtaRight" true [unary] unary (v 0) eta,
    test "EtaCaptured" false [unary,p] unary (v 1) (lam (mkApp (v 2) (v 1))),
    test "EtaConst" true [] unary constT (lam t),
    test "EtaComp" true [] unary doubleNeg (lam (mkApp neg (mkApp neg (v 0)))),
    test "EtaOpen" true [unary,unary] unary (mkApp2 comp (v 1) (v 0))
      (lam (mkApp (v 2) (mkApp (v 1) (v 0)))),
    test "EtaSwap" false [unary,unary] unary (mkApp2 comp (v 1) (v 0))
      (lam (mkApp (v 1) (mkApp (v 2) (v 0)))),
    test "Projection" true [] p (mkApp fst pair) t,
    test "ProjectionWrong" false [] p (mkApp fst pair) f,
    test "ProjectionApplied" true [] p (mkApp ret t) (mkApp neg t),
    test "ProjectionAppliedBad" false [] p (mkApp ret t) (mkApp neg f),
    test "Subtype" true [] p val t,
    test "SubtypeBad" false [] p val f,
    test "EtaNested" true [arrow p unary] (arrow p unary)
      (lam (lam (mkApp2 (v 2) (v 1) (v 0)))) (v 0),
    test "EtaNestedBad" false [arrow p unary] (arrow p unary)
      (lam (lam (mkApp2 (v 2) (v 0) (v 1)))) (v 0)]
  for (mk, first, second, levels, ty) in [
      (``Prod.mk, ``Prod.fst, ``Prod.snd, typePair, p),
      (``PProd.mk, ``PProd.fst, ``PProd.snd, [one, one], p),
      (``Sigma.mk, ``Sigma.fst, ``Sigma.snd, typePair, lam p),
      (``PSigma.mk, ``PSigma.fst, ``PSigma.snd, [one, one], lam p)] do
    let data := mkApp4 (c mk levels) p ty t f
    for (proj, expected, other) in [(first,t,f), (second,f,t)] do
      let value := mkApp3 (c proj levels) p ty data
      out := out ++ [test proj.toString true [] p value expected,
        test (proj.toString ++ "Mismatch") false [] p value other]
  for (mk, pr, us) in [(``ULift.up, ``ULift.down, typePair), (``PLift.up, ``PLift.down, [one])] do
    let expr := mkApp2 (c pr us) p (mkApp2 (c mk us) p f)
    out := out ++ [test pr.toString true [] p expr f,
      test (pr.toString ++ "Mismatch") false [] p expr t]
  return out

def main (args : List String) : IO Unit := do
  let [sysroot] := args | throw <| IO.userError "expected Lean sysroot"
  searchPathRef.set [System.FilePath.mk sysroot / "lib" / "lean"]
  let env ← importModules #[{ module := `Init }] {} 0
  unless env.header.trustLevel == 0 do throw <| IO.userError "unexpected trust level"
  let mut constants : Array ConstantInfo := #[]
  let sig18 ← signatureCases18 env
  let quant20 ← quantifiedCases20 env
  let sig21 ← signatures21 env
  let truth21 ← truthCases21 env
  for test in cases ++ cases12 ++ cases14 ++ quantCases14 ++ symmCases18 ++ sig18 ++ quant20 ++ conversionCases20 ++ equalityCases20 ++ sig21 ++ truth21 ++ extraConversion21 do
    let name := Name.str `Rules11 test.label
    if env.contains name then throw <| IO.userError s!"nonfresh {name}"
    let val : TheoremVal := { name, type := test.type, value := test.proof, levelParams := [], all := [name] }
    let ok := (Environment.addDeclCore env 0 (.thmDecl val) none true).isOk
    unless ok == test.accept do throw <| IO.userError s!"unexpected kernel result for {name}: {ok}"
    IO.println s!"{if ok then "accepted" else "rejected"}\t{name}"
    constants := constants.push (.thmInfo val)
  -- The kernel oracle never imports this mixed image. Its serialized input
  -- lets the independent reader see even the rejected terms unmodified.
  saveModuleData "Rules11.olean" `Rules11 {
    imports := #[{ module := `Init }]
    constants := constants
    constNames := constants.map ConstantInfo.name
    entries := #[]
    extraConstNames := #[] }
LEAN
if ! "$lean" --run Rules.lean "$prefix" > kernel; then cat kernel >&2; exit 1; fi
set --
while read -r result name; do
    set -- "$@" "$name"
done < kernel
status=0
"$reader" --replay Rules11.olean "$@" > actual 2> err || status=$?
test "$status" -eq 1
test ! -s err
awk -F '\t' 'BEGIN { OFS="\t" } NF!=2 { exit 2 }
    $1=="verified-closed" || $1=="verified-relative" { print "accepted",$2; next }
    $1=="unverified" { print "rejected",$2; next } { exit 2 }' actual > normalized
diff -u kernel normalized
printf 'pinned Lean kernel and proof replay agreed on %s serialized candidates\n' "$(wc -l < kernel)"
