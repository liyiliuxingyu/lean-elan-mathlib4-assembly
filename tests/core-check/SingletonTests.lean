-- SPDX-License-Identifier: Apache-2.0
prelude
set_option autoImplicit false
namespace SingletonTests
universe u v

inductive Same {α : Sort u} (x : α) : α → Prop where
  | refl : Same x x
inductive Alt {α : Sort u} (x : α) : α → Prop where
  | refl : Alt x x
structure Unique (α : Sort u) : Prop where
  all : ∀ x y : α, Same x y
structure Twin (α : Sort u) : Prop where
  all : ∀ x y : α, Same x y
structure Different (α : Sort u) : Prop where
  all : ∀ x y : α, Alt x y

axiom Pretend (α : Sort u) (x y : α) : Prop
inductive Forged (α : Sort u) : Prop where
  | mk (h : ∀ x y : α, Pretend α x y) : Forged α
inductive Extra (α : Sort u) : Prop where
  | mk (h k : ∀ x y : α, Same x y) : Extra α
structure Reverse (α : Sort u) : Prop where
  all : ∀ x y : α, Same y x

theorem make (α : Sort u) (h : ∀ x y : α, Same x y) : Unique α := Unique.mk h
theorem other (α : Sort u) (h : ∀ x y : α, Same x y) : Twin α := Twin.mk h
theorem alt (α : Sort u) (h : ∀ x y : α, Alt x y) : Different α := Different.mk h
theorem elim (α : Sort u) (s : Unique α) (x y : α) : Same x y := s.all x y
theorem twin (α : Sort u) (s : Twin α) (x y : α) : Same x y := s.all x y
theorem second (α : Sort u) (s : Different α) (x y : α) : Alt x y := s.all x y
theorem recursor (α : Sort u) (s : Unique α) (p : Unique α → Prop)
    (f : ∀ h, p (Unique.mk h)) : p s := Unique.rec (motive := p) f s
theorem parallel (α : Sort u) (s : Twin α) (p : Twin α → Prop)
    (f : ∀ h, p (Twin.mk h)) : p s := Twin.rec (motive := p) f s
theorem apply (α : Sort u) (h : ∀ x y : α, Same x y) (x y : α) : Same x y :=
  (Unique.mk h).all x y
theorem zero (p : Prop) (s : Unique p) (x y : p) : Same x y := s.all x y
theorem one (s : Unique Prop) (x y : Prop) : Same x y := s.all x y
theorem levels (α : Sort u) (β : Sort v) (s : Unique α) (t : Unique β)
    (x y : α) (b c : β) (f : Same x y → Same b c → Same x y) : Same x y :=
  f (s.all x y) (t.all b c)
theorem beta (α : Sort u) (h : ∀ x y : α, Same x y) (β : Sort v)
    (g : (∀ x y : α, Same x y) → β) (p : β → Prop) (hp : p (g h)) :
    p (Unique.rec (motive := fun _ => β) g (Unique.mk h)) := hp
theorem extra (α : Sort u) (s : Extra α) : Extra α := s
theorem axiomField (α : Sort u) (s : Forged α) : Forged α := s
theorem wrongOrder (α : Sort u) (s : Reverse α) : Reverse α := s
end SingletonTests
