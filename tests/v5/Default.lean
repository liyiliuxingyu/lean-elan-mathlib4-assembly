-- SPDX-License-Identifier: Apache-2.0
module
prelude
public import Init.Tactics
@[expose] public section
set_option autoImplicit false
namespace Default
universe u v

structure Gate (A : Type u) where
  item : A
  once : Eq item item := by rfl

structure Relation (A : Type u) where
  op : A → A
  fixed : ∀ x, Eq (op x) x := by rfl

structure Duo (A : Type u) where
  first : A
  last : A
  same : Eq first last := by rfl

structure Bare (A : Type u) where
  item : A

theorem plain {A : Type u} (a : Bare A) : Eq a.item a.item := Eq.refl a.item
theorem marker {p : Prop} (x : p) : p := x
theorem projection {A : Type u} (a : Gate A) : Eq a.item a.item := a.once
theorem apply {A : Type u} (r : Relation A) (x : A) : Eq (r.op x) x := r.fixed x
theorem two {A : Type u} (a : Duo A) : Eq a.first a.last := a.same
theorem build {A : Type u} (x : A) :
    Eq (Gate.mk x (Eq.refl x)).item x := Eq.refl x
theorem elim {A : Type u} (x : Duo A) : Eq x.first x.last :=
  Duo.rec (motive := fun d => Eq d.first d.last) (fun _ _ h => h) x
theorem both {A : Type u} {B : Type v} (x : Gate A) (y : Gate B) :
    And (Eq x.item x.item) (Eq y.item y.item) := And.intro x.once y.once

def phrase : Lean.Syntax :=
  Lean.Syntax.node Lean.SourceInfo.none
    (Lean.Name.mkStr8 "甲" "а" "a" "δ" "證" "明" "🙂" "r")
    (Array.push (Array.push Array.empty (Lean.mkAtom "a")) Lean.Syntax.missing)

theorem carrier {A : Type u} (a : autoParam A phrase) : Eq a a := Eq.refl a
theorem proof {P : Prop} (x : autoParam P phrase) : P := x
theorem keep {A : Sort u} (f : A → A) (x : autoParam A phrase) :
    Eq (f x) (f x) := Eq.refl (f x)

structure Chain (A : Type u) where
  a : A
  b : A
  c : A
  ab : Eq a b := by rfl
  bc : Eq b c := by first | rfl

theorem chain {A : Type u} (x : Chain A) : Eq x.a x.c := Eq.trans x.ab x.bc
theorem remember {A : Type u} (x : Chain A) : Eq x.a x.b :=
  Chain.rec (motive := fun y => Eq y.a y.b) (fun _ _ _ h _ => h) x
theorem reverse {A : Type u} (x : Chain A) : Eq x.c x.b := Eq.symm x.bc

structure ByTerm (A : Type u) where
  x : A
  hx : Eq x x := by exact Eq.refl x

theorem term {A : Type u} (x : ByTerm A) : Eq x.x x.x := x.hx

end Default
#print axioms Default.plain
#print axioms Default.marker
#print axioms Default.projection
#print axioms Default.apply
#print axioms Default.two
#print axioms Default.build
#print axioms Default.elim
#print axioms Default.both

#print axioms Default.carrier
#print axioms Default.proof
#print axioms Default.keep
#print axioms Default.chain
#print axioms Default.remember
#print axioms Default.reverse
#print axioms Default.term
#print axioms Default.Gate.once
#print axioms Default.Relation.fixed
#print axioms Default.Duo.same
#print axioms Default.Chain.ab
#print axioms Default.Chain.bc
#print axioms Default.ByTerm.hx
#print axioms Lean.Syntax
#print axioms Lean.Syntax.missing
#print axioms Lean.Syntax.node
#print axioms Lean.SourceInfo.none
#print axioms Lean.mkAtom
#print axioms Array.empty
#print axioms Array.push
#print axioms Lean.Name.mkStr1
#print axioms Lean.Name.mkStr2
#print axioms Lean.Name.mkStr3
#print axioms Lean.Name.mkStr4
#print axioms Lean.Name.mkStr5
#print axioms Lean.Name.mkStr6
#print axioms Lean.Name.mkStr7
#print axioms Lean.Name.mkStr8
#print axioms Lean.Syntax.atom
#print axioms Lean.Syntax.ident
#print axioms String.toRawSubstring
#print axioms List.nil
#print axioms Lean.Syntax.Preresolved
