-- SPDX-License-Identifier: Apache-2.0
module
prelude
public import Init.Prelude
@[expose] public section
set_option autoImplicit false

namespace DataFields
universe u

inductive Switch where
  | on
  | off
structure Cast (A : Type u) where
  run : Nat → A
structure Right (A : Type u) where
  run : A → Nat → A
structure Left (A : Type u) where
  run : Switch → A → A
-- Alternative field domains used by the recursor mutation tests.
structure AlternateCast (A : Type u) where
  run : Switch → A
structure AlternateRight (A : Type u) where
  run : A → Switch → A
structure AlternateLeft (A : Type u) where
  run : Nat → A → A
structure BadResult (A : Type u) where
  run : Nat → A → Nat
structure Dependent (A : Type u) where
  run : (k : Nat) → Eq k k → A
structure Extra (A : Type u) where
  run : Nat → A
  tag : Nat

theorem cast (A : Type u) (f : Nat → A) (i : Nat) :
    Eq ((Cast.mk f).run i) (f i) := rfl
theorem castEta (A : Type u) (s : Cast A) :
    Eq (Cast.mk s.run) s := rfl
theorem castCases (A : Type u) (s : Cast A) (P : Cast A → Prop)
    (f : ∀ g, P (Cast.mk g)) : P s := Cast.rec (motive := P) f s
theorem castBeta (A : Type u) (f : Nat → A) :
    Eq (Cast.rec (motive := fun _ => Nat → A) (fun g => g) (Cast.mk f)) f := rfl
theorem right (A : Type u) (f : A → Nat → A) (a : A) (i : Nat) :
    Eq ((Right.mk f).run a i) (f a i) := rfl
theorem rightProjection (A : Type u) (s : Right A) (a : A) (p : A → Prop)
    (h : ∀ y, p y) (i : Nat) : p (s.run a i) := h (s.run a i)
theorem rightCases (A : Type u) (s : Right A) (P : Right A → Prop)
    (f : ∀ g, P (Right.mk g)) : P s := Right.rec (motive := P) f s
theorem rightBeta (A : Type u) (f : A → Nat → A) :
    Eq (Right.rec (motive := fun _ => A → Nat → A) (fun g => g) (Right.mk f)) f := rfl
theorem left (A : Type u) (f : Switch → A → A) (a : A) :
    Eq ((Left.mk f).run Switch.on a) (f Switch.on a) := rfl
theorem leftEta (A : Type u) (s : Left A) :
    Eq (Left.mk s.run) s := rfl
theorem leftCases (A : Type u) (s : Left A) (P : Left A → Prop)
    (f : ∀ g, P (Left.mk g)) : P s := Left.rec (motive := P) f s
theorem leftBeta (A : Type u) (f : Switch → A → A) :
    Eq (Left.rec (motive := fun _ => Switch → A → A) (fun g => g) (Left.mk f)) f := rfl
theorem imported (A : Type u) (f : A → Nat → A) (a : A) (n : Nat) :
    Eq (@NatPow.pow A (NatPow.mk f) a n) (f a n) := rfl
theorem importedRec (A : Type u) (s : NatPow A) (P : NatPow A → Prop)
    (f : ∀ g, P (NatPow.mk g)) : P s := NatPow.rec (motive := P) f s

theorem bad (A : Type u) (s : BadResult A) : Eq s s := rfl
theorem dep (A : Type u) (s : Dependent A) : Eq s s := rfl
theorem extra (A : Type u) (s : Extra A) : Eq s s := rfl

end DataFields
