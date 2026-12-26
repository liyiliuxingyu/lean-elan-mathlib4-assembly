-- SPDX-License-Identifier: Apache-2.0
prelude
set_option autoImplicit false
namespace ProductTests
universe u v w

structure Pair.{r,s} (α : Type r) (β : Type s) where
  fst : α
  snd : β
structure Twin.{r,s} (α : Type r) (β : Type s) where
  left : α
  right : β
structure Both.{r,s} (α : Sort r) (β : Sort s) : Sort (max r s 1) where
  left : α
  right : β
structure Box (α : Sort u) : Type u where
  down : α
structure Raise.{r,s} (α : Type s) : Type (max s r) where
  down : α
structure Up.{r,s} (α : Sort s) : Sort (max s (max r 1)) where
  down : α

inductive Wrong (α : Type u) (β : Type v) where
  | mk (y : β) (x : α)
inductive Extra (α : Type u) where
  | mk (x y : α)
inductive TooHigh (α : Sort u) : Type (u+1) where
  | mk (x : α)

theorem pair (α : Type u) (β : Type v) (a : α) (b : β)
    (p : Pair α β → Prop) (h : ∀ z, p z) : p (Pair.mk a b) := h (Pair.mk a b)
theorem first (α : Type u) (β : Type v) (z : Pair α β)
    (p : α → Prop) (h : ∀ x, p x) : p z.fst := h z.fst
theorem second (α : Type u) (β : Type v) (z : Pair α β)
    (p : β → Prop) (h : ∀ y, p y) : p z.snd := h z.snd
theorem twin (α : Type u) (β : Type v) (z : Twin α β)
    (p : β → Prop) (h : ∀ y, p y) : p z.right := h z.right
theorem useBoth (α : Sort u) (β : Sort v) (z : Both α β)
    (p : α → β → Prop) (h : ∀ x y, p x y) : p z.left z.right := h z.left z.right
theorem withProof (α : Type u) (p : Prop) (z : Both α p) : p := z.right
theorem down (α : Sort u) (z : Box α) (p : α → Prop) (h : ∀ x, p x) : p z.down := h z.down
theorem lower (α : Type v) (z : Raise.{u,v} α)
    (p : α → Prop) (h : ∀ x, p x) : p z.down := h z.down
theorem other (α : Sort v) (z : Up.{u,v} α)
    (p : α → Prop) (h : ∀ x, p x) : p z.down := h z.down
theorem atProp (p : Prop) (s : Up.{0,0} p) : p := s.down
theorem levels (α : Type u) (β : Type v) (γ : Type w)
    (a : Pair α β) (b : Pair α γ) (c : Pair γ β)
    (p : β → γ → γ → Prop) (h : ∀ x y z, p x y z) :
    p a.snd b.snd c.fst := h a.snd b.snd c.fst
theorem nested (α : Type u) (β : Type v) (z : Box (Pair α β))
    (p : α → Prop) (h : ∀ x, p x) : p z.down.fst := h z.down.fst
theorem recursor (α : Type u) (β : Type v) (z : Pair α β)
    (p : Pair α β → Prop) (h : ∀ a b, p (Pair.mk a b)) : p z :=
  Pair.rec (motive := p) h z
theorem elim (α : Sort u) (β : Sort v) (z : Both α β)
    (p : Both α β → Prop) (h : ∀ a b, p (Both.mk a b)) : p z :=
  Both.rec (motive := p) h z
theorem unbox (α : Sort u) (z : Box α)
    (p : Box α → Prop) (h : ∀ a, p (Box.mk a)) : p z := Box.rec (motive := p) h z
theorem recRaise (α : Type v) (z : Raise.{u,v} α)
    (p : Raise.{u,v} α → Prop) (h : ∀ a, p (Raise.mk a)) : p z :=
  Raise.rec (motive := p) h z
theorem recUp (α : Sort v) (z : Up.{u,v} α)
    (p : Up.{u,v} α → Prop) (h : ∀ a, p (Up.mk a)) : p z :=
  Up.rec (motive := p) h z
theorem beta (α : Type u) (β : Type v) (γ : Sort w) (a : α) (b : β)
    (f : α → β → γ) (p : γ → Prop) (h : p (f a b)) :
    p (Pair.rec (motive := fun _ => γ) f (Pair.mk a b)) := h
theorem betaBox (α : Sort u) (β : Sort v) (a : α) (f : α → β) (p : β → Prop)
    (h : p (f a)) : p (Box.rec (motive := fun _ => β) f (Box.mk a)) := h
theorem firstMk (α : Type u) (β : Type v) (a : α) (b : β)
    (p : α → Prop) (h : p a) : p (Pair.mk a b).fst := h
theorem secondMk (α : Type u) (β : Type v) (a : α) (b : β)
    (p : β → Prop) (h : p b) : p (Pair.mk a b).snd := h
theorem eta (α : Type u) (β : Type v) (z : Pair α β)
    (p : Pair α β → Prop) (h : p z) : p (Pair.mk z.fst z.snd) := h
theorem reverse (α : Type u) (β : Type v) (z : Pair α β)
    (p : Pair α β → Prop) (h : p (Pair.mk z.fst z.snd)) : p z := h
theorem equalLevels (α : Type u) (z : Pair α α)
    (p : Pair α α → Prop) (h : p z) : p (Pair.mk z.fst z.snd) := h
theorem etaBoth (α : Sort u) (β : Sort v) (z : Both α β)
    (p : Both α β → Prop) (h : p z) : p (Both.mk z.left z.right) := h
theorem upDown (α : Sort u) (z : Box α)
    (p : Box α → Prop) (h : p z) : p (Box.mk z.down) := h
theorem reverseUp (α : Sort v) (z : Up.{u,v} α)
    (p : Up.{u,v} α → Prop) (h : p (Up.mk z.down)) : p z := h
theorem neutral (α : Type u) (β : Type v) (z : Pair α β) (p : α → Prop)
    (h : p z.fst) : p (Pair.rec (motive := fun _ => α) (fun a _ => a) z) := h
theorem neutralSecond (α : Type u) (β : Type v) (z : Pair α β) (p : β → Prop)
    (h : p z.snd) : p (Pair.rec (motive := fun _ => β) (fun _ b => b) z) := h
theorem viaApp (α : Type u) (β : Type v) (f : α → Pair α β) (a : α)
    (p : Pair α β → Prop) (h : p (f a)) : p (Pair.mk (f a).fst (f a).snd) := h
theorem wrong (α : Type u) (β : Type v) (z : Wrong α β)
    (p : Wrong α β → Prop) (h : ∀ t, p t) : p z := h z
theorem extra (α : Type u) (z : Extra α)
    (p : Extra α → Prop) (h : ∀ t, p t) : p z := h z
theorem high (α : Sort u) (z : TooHigh α)
    (p : TooHigh α → Prop) (h : ∀ t, p t) : p z := h z
end ProductTests
