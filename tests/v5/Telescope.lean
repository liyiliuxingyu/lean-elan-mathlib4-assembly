-- SPDX-License-Identifier: Apache-2.0
module
prelude
public import Init.Prelude
@[expose] public section
set_option autoImplicit false
namespace Telescope
universe u v
structure Choice (A : Type u) where
  first : A
  next : A → A
  steady : Eq (next first) first

structure Pack where
  A : Type u
  point : A
  F : A → Prop
  ok : F point

structure Family (A : Type u) (B : A → Type v) where
  a : A
  b : B a
  test : B a → Prop
  ok : test b

structure Plain where
  pred : Prop
  proof : pred

structure Twin (A : Type u) where
  x : A
  y : A

structure Guard (A : Type u) (x : A) (p : A → Prop) : Prop where
  ok : p x
  unique : ∀ y, p y → Eq y x

structure Outer (A : Type u) where
  inner : Choice A
  fixed : Eq (inner.next inner.first) inner.first

structure Shadow (A : Type u) where
  x : A
  y : A

structure Wide (A : Type u) where
  f0 : A
  f1 : A
  f2 : A
  f3 : A
  f4 : A
  f5 : A
  f6 : A
  f7 : A
  f8 : A
  f9 : A
  f10 : A
  f11 : A
  f12 : A
  f13 : A
  f14 : A
  f15 : A

theorem marker {P : Prop} (p : P) : P := p
theorem identity {A : Type u} (s : Choice A) : Eq s s := Eq.refl s
theorem take {A : Type u} (s : Choice A) : Eq (s.next s.first) s.first := s.steady
theorem make {A : Type u} (x : A) (f : A → A) (h : Eq (f x) x) :
    Eq (Choice.mk x f h).first x := Eq.refl x
theorem iota {A : Type u} (x : A) (f : A → A) (h : Eq (f x) x) :
    Eq ((Choice.mk x f h).next x) x := (Choice.mk x f h).steady
theorem pack (s : Pack) : s.F s.point := s.ok
theorem family {A : Type u} {B : A → Type v} (s : Family A B) : s.test s.b := s.ok
theorem plain (s : Plain) : s.pred := s.proof
theorem twin {A : Type u} (x y : A) : Eq (Twin.mk x y).y y := Eq.refl y
theorem pair {A : Type u} {B : Type v} (a : Choice A) (b : Choice B) :
    And (Eq (a.next a.first) a.first) (Eq (b.next b.first) b.first) := And.intro a.steady b.steady
theorem guard {A : Type u} (x : A) (p : A → Prop) (s : Guard A x p) : p x := s.ok
theorem outer {A : Type u} (s : Outer A) : Eq (s.inner.next s.inner.first) s.inner.first := s.fixed
theorem unpack (s : Pack) : Eq (Pack.mk s.A s.point s.F s.ok) s := Eq.refl s
theorem rebuild {A : Type u} (s : Choice A) : Eq s (Choice.mk s.first s.next s.steady) := Eq.refl s
theorem fields {A : Type u} (s : Twin A) : Eq (Twin.mk s.x s.y) s := Eq.refl s
theorem nest {A : Type u} (s : Outer A) :
    Eq (Outer.mk (Choice.mk s.inner.first s.inner.next s.inner.steady) s.fixed) s := Eq.refl s
theorem inst (s : Choice Prop) : Eq s (Choice.mk s.first s.next s.steady) := Eq.refl s
theorem same {A : Type u} (s : Shadow A) : Eq (Shadow.mk s.x s.y) s := Eq.refl s
theorem mix {A : Type u} (s : Twin A) (p : Shadow A) :
    Eq (Twin.mk s.x p.y).y p.y := Eq.refl p.y
theorem many {A : Type u} (t : Wide A) :
    Eq (Wide.mk t.f0 t.f1 t.f2 t.f3 t.f4 t.f5 t.f6 t.f7 t.f8 t.f9 t.f10 t.f11 t.f12 t.f13 t.f14 t.f15) t := Eq.refl t
theorem both (s : Family Prop (fun _ => Prop)) : s.test s.b := s.ok
theorem independent (s : Family Prop (fun _ => Prop)) (a : Choice Prop) :
    And (s.test s.b) (Eq (a.next a.first) a.first) := And.intro s.ok a.steady
end Telescope
#print axioms Telescope.Choice.steady
#print axioms Telescope.Family.ok
#print axioms Telescope.Guard.ok
#print axioms Telescope.Guard.unique
#print axioms Telescope.Outer.fixed
#print axioms Telescope.Pack.ok
#print axioms Telescope.Plain.proof
#print axioms Telescope.both
#print axioms Telescope.family
#print axioms Telescope.fields
#print axioms Telescope.guard
#print axioms Telescope.identity
#print axioms Telescope.independent
#print axioms Telescope.inst
#print axioms Telescope.iota
#print axioms Telescope.make
#print axioms Telescope.many
#print axioms Telescope.marker
#print axioms Telescope.mix
#print axioms Telescope.nest
#print axioms Telescope.outer
#print axioms Telescope.pack
#print axioms Telescope.pair
#print axioms Telescope.plain
#print axioms Telescope.rebuild
#print axioms Telescope.same
#print axioms Telescope.take
#print axioms Telescope.twin
#print axioms Telescope.unpack
