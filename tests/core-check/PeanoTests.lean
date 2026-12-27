-- SPDX-License-Identifier: Apache-2.0
prelude
set_option autoImplicit false
namespace PeanoTests

inductive Count : Type where
  | zero
  | succ (n : Count)

inductive Twin : Type where
  | zero
  | succ (n : Twin)

inductive Tree : Type where
  | leaf
  | fork (l r : Tree)

inductive Reverse : Type where
  | next (n : Reverse)
  | start

inductive Maybe : Type where
  | none
  | some (n : Count)

theorem induction (p : Count → Prop) (z : p Count.zero)
    (s : ∀ i, p i → p (Count.succ i)) (n : Count) : p n :=
  Count.rec (motive := p) z s n
theorem parallel (p : Twin → Prop) (z : p Twin.zero)
    (s : ∀ i, p i → p (Twin.succ i)) (n : Twin) : p n :=
  Twin.rec (motive := p) z s n
theorem binary (p : Tree → Prop) (z : p Tree.leaf)
    (s : ∀ l r, p l → p r → p (Tree.fork l r)) (n : Tree) : p n :=
  Tree.rec (motive := p) z s n
theorem reversed (p : Reverse → Prop) (z : p Reverse.start)
    (s : ∀ i, p i → p (Reverse.next i)) (n : Reverse) : p n :=
  Reverse.rec (motive := p) s z n
theorem external (p : Maybe → Prop) (z : p Maybe.none)
    (s : ∀ i, p (Maybe.some i)) (n : Maybe) : p n :=
  Maybe.rec (motive := p) z s n

noncomputable def fold.{u} (α : Sort u) (z : α) (s : Count → α → α) (n : Count) : α :=
  Count.rec (motive := fun _ => α) z s n
noncomputable def prior (n : Count) : Count :=
  Count.rec (motive := fun _ => Count) Count.zero (fun i _ => i) n
noncomputable def walk.{u} (p : Count → Sort u) (z : p Count.zero)
    (s : ∀ i, p i → p (Count.succ i)) (n : Count) : p n :=
  Count.rec (motive := p) z s n

theorem base.{u} (α : Sort u) (z : α) (s : Count → α → α)
    (p : α → Prop) (h : p z) : p (fold α z s Count.zero) := h
theorem step.{u} (α : Sort u) (z : α) (s : Count → α → α) (n : Count)
    (p : α → Prop) (h : p (s n (fold α z s n))) : p (fold α z s (Count.succ n)) := h
theorem twice.{u} (α : Sort u) (z : α) (s : Count → α → α) (p : α → Prop)
    (h : p (s (Count.succ Count.zero) (s Count.zero z))) (_hz : p z) :
    p (fold α z s (Count.succ (Count.succ Count.zero))) := h
theorem previous (p : Count → Prop) (n : Count) (h : p n) (_hz : p Count.zero) :
    p (prior (Count.succ n)) := h
theorem atZero (p : Count → Prop) (h : p Count.zero) : p (prior Count.zero) := h
theorem blocked (p : Count → Prop) (n : Count) (h : p (prior n))
    (_hz : p Count.zero) (_hn : p n) : p (prior n) := h
theorem nested (p : Count → Prop) (n : Count) (h : p n) :
    p (prior (prior (Count.succ (Count.succ n)))) := h
theorem dependentStep.{u} (p : Count → Sort u) (z : p Count.zero)
    (s : ∀ i, p i → p (Count.succ i)) (n : Count)
    (q : p (Count.succ n) → Prop) (h : q (s n (walk p z s n))) :
    q (walk p z s (Count.succ n)) := h
theorem neutral.{u} (α : Sort u) (z : α) (f : Count → α → α) (n : Count)
    (p : α → Prop) (h : p (fold α z f n)) (_hz : p z) :
    p (fold α z f n) := h
theorem twoFamilies (p : Count → Prop) (q : Twin → Prop) (h : p Count.zero)
    (s : ∀ i, p i → p (Count.succ i)) (n : Count)
    (z : p n → q Twin.zero) (t : ∀ i, q i → q (Twin.succ i)) (m : Twin) : q m :=
  Twin.rec (motive := q) (z (Count.rec (motive := p) h s n)) t m
theorem twoLevels.{u} (α : Sort u) (a : α) (s : Count → α → α)
    (p : α → Prop) (h : p a) :
    p (fold α a s (prior (Count.succ Count.zero))) := h

end PeanoTests
