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

def main (args : List String) : IO Unit := do
  let [sysroot] := args | throw <| IO.userError "expected Lean sysroot"
  searchPathRef.set [System.FilePath.mk sysroot / "lib" / "lean"]
  let env ← importModules #[{ module := `Init }] {} 0
  unless env.header.trustLevel == 0 do throw <| IO.userError "unexpected trust level"
  let mut constants : Array ConstantInfo := #[]
  for test in cases ++ cases12 do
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
