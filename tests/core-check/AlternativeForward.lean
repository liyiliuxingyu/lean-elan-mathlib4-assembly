-- SPDX-License-Identifier: Apache-2.0
prelude
import AlternativeTests
set_option autoImplicit false
open AlternativeTests
universe u

inductive Imported : Type where
  | left (n : Count)
  | right (n : Count)
structure ImportedOrd (A : Type u) where
  cmp : A → A → Axis

theorem acrossCenter (A : Sort u) (a b c : A) (p : A → Prop) (ha : p a) (hb : p b) (hc : p c) :
    p (choose A a b c Axis.center) := center A a b c p ha hb hc
theorem acrossAxis (p : Axis → Prop) (x : Axis) (a : p Axis.west) (b : p Axis.center)
    (c : p Axis.east) : p x := axis p x a b c
theorem acrossSigned (p : Signed → Prop) (s : Signed) (f : ∀ n, p (Signed.pos n))
    (g : ∀ n, p (Signed.neg n)) : p s := signed p s f g
theorem acrossBoth (p : Count → Prop) (n : Count) (h : p (Count.next n)) :
    p (visit Count Count.next (fun x => x)
      (choose Signed (Signed.neg n) (Signed.pos n) (Signed.neg n) Axis.center)) := useBoth p n h
theorem importedRec (p : Imported → Prop) (s : Imported) (f : ∀ n, p (Imported.left n))
    (g : ∀ n, p (Imported.right n)) : p s := Imported.rec (motive := p) f g s
theorem importedField (p : Count → Prop) (n : Count) (h : p (Count.next n)) :
    p (Imported.rec (motive := fun _ => Count) Count.next (fun x => x) (Imported.left n)) := h
theorem importedOrd (A : Type u) (s : ImportedOrd A) (p : ImportedOrd A → Prop)
    (h : ∀ f, p (ImportedOrd.mk f)) : p s := ImportedOrd.rec (motive := p) h s
