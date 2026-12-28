-- SPDX-License-Identifier: Apache-2.0
module
prelude
public import Init.Prelude
@[expose] public section
set_option autoImplicit false

namespace Bounded

structure Same (n : Nat) where
  val : Nat
  prop : Eq val n
structure Less (n : Nat) where
  val : Nat
  prop : LT.lt val n
structure Reverse (n : Nat) where
  val : Nat
  prop : Eq n val
structure Missing (n : Nat) where
  val : Nat
  prop : Eq val val
structure Third (n : Nat) where
  val : Nat
  prop : Eq val n
  extra : Nat

theorem value (n x : Nat) (h : Eq x n) :
    Eq (Same.val (Same.mk x h)) x := rfl
theorem proof (n : Nat) (z : Same n) : Eq z.val n := z.prop
theorem eta (n : Nat) (z : Same n) : Eq (Same.mk z.val z.prop) z := rfl
theorem cases (n : Nat) (z : Same n) (P : Same n → Prop)
    (f : ∀ x h, P (Same.mk x h)) : P z :=
  Same.rec (motive := P) f z
theorem beta (n x : Nat) (h : Eq x n) :
    Eq (Same.rec (motive := fun _ => Nat) (fun v _ => v) (Same.mk x h)) x := rfl

theorem lessValue (n x : Nat) (h : LT.lt x n) :
    Eq (Less.val (Less.mk x h)) x := rfl
theorem lessProof (n : Nat) (z : Less n) : LT.lt z.val n := z.prop
theorem lessEta (n : Nat) (z : Less n) : Eq (Less.mk z.val z.prop) z := rfl
theorem lessCases (n : Nat) (z : Less n) (P : Less n → Prop)
    (f : ∀ x h, P (Less.mk x h)) : P z := Less.rec (motive := P) f z
theorem lessBeta (n x : Nat) (h : LT.lt x n) :
    Eq (Less.rec (motive := fun _ => Nat) (fun v _ => v) (Less.mk x h)) x := rfl

theorem finValue (n x : Nat) (h : LT.lt x n) :
    Eq (Fin.val (Fin.mk x h)) x := rfl
theorem finProof (n : Nat) (z : Fin n) : LT.lt z.val n := z.isLt
theorem finEta (n : Nat) (z : Fin n) : Eq (Fin.mk z.val z.isLt) z := rfl
theorem finCases (n : Nat) (z : Fin n) (P : Fin n → Prop)
    (f : ∀ x h, P (Fin.mk x h)) : P z := Fin.rec (motive := P) f z
theorem finBeta (n x : Nat) (h : LT.lt x n) :
    Eq (Fin.rec (motive := fun _ => Nat) (fun v _ => v) (Fin.mk x h)) x := rfl

theorem sameNeutral (n : Nat) (z : Same n) :
    Eq (Same.rec (motive := fun _ => Nat) (fun v _ => v) z) z.val := rfl
theorem finNeutral (n : Nat) (z : Fin n) :
    Eq (Fin.rec (motive := fun _ => Nat) (fun v _ => v) z) z.val := rfl
theorem finEtaRev (n : Nat) (z : Fin n) : Eq z (Fin.mk z.val z.isLt) := rfl
theorem finEtaBoth (n : Nat) (z : Fin n) :
    Eq (Fin.mk z.val z.isLt) (Fin.mk z.val z.isLt) := rfl
theorem two (n m : Nat) (x : Fin n) (y : Fin m) :
    Eq (Fin.mk x.val x.isLt) x → Eq (Fin.mk y.val y.isLt) y := fun _ => rfl
theorem reversed (n : Nat) (z : Reverse n) : Eq z z := rfl
theorem missing (n : Nat) (z : Missing n) : Eq z z := rfl
theorem extra (n : Nat) (z : Third n) : Eq z z := rfl

end Bounded
