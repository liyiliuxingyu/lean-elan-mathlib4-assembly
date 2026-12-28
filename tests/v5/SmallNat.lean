-- SPDX-License-Identifier: Apache-2.0
module
prelude
public import Init.Prelude
@[expose] public section
set_option autoImplicit false

namespace SmallNat
universe u

structure Count (A : Sort u) where
  count : A → Nat

structure Cell (A : Type u) (k : Nat) where
  get : A

inductive Single : Type where
  | tip

theorem z : Eq (0 : Nat) Nat.zero := rfl
theorem o : Eq (1 : Nat) (Nat.succ Nat.zero) := rfl
theorem t : Eq (2 : Nat) (Nat.succ (Nat.succ Nat.zero)) := rfl
theorem bound : Eq (64 : Nat) (64 : Nat) := rfl
theorem over : Eq (65 : Nat) (65 : Nat) := rfl

theorem applyCount (A : Sort u) (f : A → Nat) (a : A) :
    Eq (Count.count (Count.mk f) a) (f a) := rfl
theorem applyCell (A : Type u) (k : Nat) (a : A) :
    Eq (Cell.get (Cell.mk (k := k) a)) a := rfl
theorem countRec (A : Sort u) (x : Count A) (P : Count A → Prop)
    (f : ∀ g : A → Nat, P (Count.mk g)) : P x :=
  Count.rec (motive := P) f x
theorem cellRec (A : Type u) (k : Nat) (x : Cell A k) (P : Cell A k → Prop)
    (f : ∀ a : A, P (Cell.mk a)) : P x :=
  Cell.rec (motive := P) f x
theorem countBeta (A : Sort u) (f : A → Nat) :
    Eq (Count.rec (motive := fun _ => A → Nat) (fun g => g) (Count.mk f)) f := rfl
theorem cellBeta (A : Type u) (k : Nat) (a : A) :
    Eq (Cell.rec (motive := fun _ => A) (fun x => x) (Cell.mk (k := k) a)) a := rfl
theorem neutral (x : Single) (n : Nat) :
    Eq (Single.rec (motive := fun _ => Nat) n x) n := rfl
theorem neutralPoly (x : PUnit.{u}) (n : Nat) :
    Eq (PUnit.rec (motive := fun _ => Nat) n x) n := rfl

end SmallNat
