-- SPDX-License-Identifier: Apache-2.0
module
prelude
public import Init.Prelude
@[expose] public section
set_option autoImplicit false
namespace Owner
universe u v

inductive Signed where
  | positive : Nat → Signed
  | negative : Nat → Signed

structure Action (A : Type u) where
  run : Signed → A → A

structure Convert (A : Type u) where
  run : Signed → A

structure Other (A : Type u) where
  run : Signed → A

theorem late {A : Type u} (s : Convert A) (x : Signed) : Eq (s.run x) (s.run x) :=
  Eq.refl (s.run x)
theorem early {A : Type u} (x : Signed) (s : Convert A) : Eq (s.run x) (s.run x) :=
  Eq.refl (s.run x)
theorem double {A : Type u} (s : Action A) (x : Signed) (a : A) :
    Eq (s.run x a) (s.run x a) := Eq.refl (s.run x a)
theorem literal {A : Type u} (s : Convert A) (n : Nat) :
    Eq (s.run (Signed.positive n)) (s.run (Signed.positive n)) :=
  Eq.refl (s.run (Signed.positive n))
theorem mixed {A : Type u} {B : Type v} (s : Convert A) (t : Convert B) (x : Signed) :
    And (Eq (s.run x) (s.run x)) (Eq (t.run x) (t.run x)) :=
  And.intro (late s x) (late t x)
theorem disjoint {A : Type u} (s : Convert A) (t : Other A) (x : Signed) :
    And (Eq (s.run x) (s.run x)) (Eq (t.run x) (t.run x)) :=
  And.intro (Eq.refl (s.run x)) (Eq.refl (t.run x))
theorem separate {A : Type u} (s : Convert A) (_t : Convert A) (x : Signed) :
    Eq (s.run x) (s.run x) := Eq.refl (s.run x)
theorem constructor {A : Type u} (s : Convert A) :
    Eq (Convert.mk s.run) s := Eq.refl s

end Owner
#print axioms Owner.constructor
#print axioms Owner.disjoint
#print axioms Owner.double
#print axioms Owner.early
#print axioms Owner.late
#print axioms Owner.literal
#print axioms Owner.mixed
#print axioms Owner.separate
