-- SPDX-License-Identifier: Apache-2.0
prelude
set_option autoImplicit false
namespace DependentTests
universe u v w

structure Bundle.{r,s} (α : Type r) (β : α → Type s) where
  fst : α
  snd : β fst
structure Other.{r,s} (α : Type r) (β : α → Type s) where
  left : α
  right : β left
structure Total.{r,s} (α : Sort r) (β : α → Sort s) : Sort (max r s 1) where
  fst : α
  snd : β fst
structure Filtered (α : Sort u) (p : α → Prop) : Sort (max 1 u) where
  val : α
  property : p val

structure Extra (α : Type u) (β : α → Type v) where
  a : α
  b : β a
  c : α
structure Wrong (α : Sort u) (p : α → Prop) : Sort (max 1 u) where
  a : α
  all : ∀ x, p x
inductive TooHigh (α : Type u) (β : α → Type v) : Type (max (u+1) v) where
  | mk (x : α) (y : β x)

theorem make (α : Type u) (β : α → Type v) (x : α) (y : β x)
    (p : Bundle α β → Prop) (h : ∀ z, p z) : p (Bundle.mk x y) := h (Bundle.mk x y)
theorem first (α : Type u) (β : α → Type v) (z : Bundle α β)
    (p : α → Prop) (h : ∀ x, p x) : p z.fst := h z.fst
theorem second (α : Type u) (β : α → Type v) (z : Bundle α β)
    (p : ∀ x, β x → Prop) (h : ∀ x y, p x y) : p z.fst z.snd := h z.fst z.snd
theorem other (α : Type u) (β : α → Type v) (z : Other α β)
    (p : ∀ x, β x → Prop) (h : ∀ x y, p x y) : p z.left z.right := h z.left z.right
theorem total (α : Sort u) (β : α → Sort v) (z : Total α β)
    (p : ∀ x, β x → Prop) (h : ∀ x y, p x y) : p z.fst z.snd := h z.fst z.snd
theorem property (α : Sort u) (p : α → Prop) (z : Filtered α p) : p z.val := z.property
theorem atProp (α : Prop) (p : α → Prop) (z : Filtered α p) : p z.val := z.property
theorem receives (α : Sort u) (p : α → Prop) (x : α) (h : p x)
    (q : Filtered α p → Prop) (g : ∀ z, q z) : q (Filtered.mk x h) := g (Filtered.mk x h)
theorem concrete (α : Type u) (β : α → Type v) (x : α) (y : β x)
    (p : β x → Prop) (h : p y) : p (Bundle.mk x y).snd := h
theorem proofField (α : Sort u) (p : α → Prop) (x : α) (h : p x) :
    p (Filtered.mk x h).val := (Filtered.mk x h).property
theorem nested (α : Type u) (β : α → Type v) (p : Bundle α β → Prop)
    (z : Filtered (Bundle α β) p) (q : ∀ x, β x → Prop)
    (h : ∀ x y, q x y) : q z.val.fst z.val.snd := h z.val.fst z.val.snd
theorem levels (α : Type u) (β : α → Type v) (γ : α → Type w)
    (z : Bundle α β) (t : Bundle α γ) (p : β z.fst → γ t.fst → Prop)
    (h : ∀ a b, p a b) : p z.snd t.snd := h z.snd t.snd
theorem same (α : Type u) (z : Bundle α (fun _ => α))
    (p : α → α → Prop) (h : p z.fst z.snd) : p z.fst z.snd := h

theorem recursor (α : Type u) (β : α → Type v) (z : Bundle α β)
    (p : Bundle α β → Prop) (h : ∀ x y, p (Bundle.mk x y)) : p z :=
  Bundle.rec (motive := p) h z
theorem eliminate (α : Sort u) (β : α → Sort v) (z : Total α β)
    (p : Total α β → Prop) (h : ∀ x y, p (Total.mk x y)) : p z :=
  Total.rec (motive := p) h z
theorem select (α : Sort u) (p : α → Prop) (z : Filtered α p)
    (q : Filtered α p → Prop) (h : ∀ x y, q (Filtered.mk x y)) : q z :=
  Filtered.rec (motive := q) h z
theorem beta (α : Type u) (β : α → Type v) (γ : Sort w) (a : α) (b : β a)
    (f : ∀ x, β x → γ) (p : γ → Prop) (h : p (f a b)) :
    p (Bundle.rec (motive := fun _ => γ) f (Bundle.mk a b)) := h
theorem neutral (α : Type u) (β : α → Type v) (z : Bundle α β)
    (p : β z.fst → Prop) (h : p z.snd) :
    p (Bundle.rec (motive := fun t => β t.fst) (fun _ y => y) z) := h
theorem eta (α : Type u) (β : α → Type v) (z : Bundle α β)
    (p : Bundle α β → Prop) (h : p z) : p (Bundle.mk z.fst z.snd) := h
theorem rev (α : Type u) (β : α → Type v) (z : Bundle α β)
    (p : Bundle α β → Prop) (h : p (Bundle.mk z.fst z.snd)) : p z := h
theorem totalEta (α : Sort u) (β : α → Sort v) (z : Total α β)
    (p : Total α β → Prop) (h : p z) : p (Total.mk z.fst z.snd) := h
theorem filteredEta (α : Sort u) (p : α → Prop) (z : Filtered α p)
    (q : Filtered α p → Prop) (h : q z) : q (Filtered.mk z.val z.property) := h
theorem equalLevels (α : Type u) (z : Bundle α (fun _ => α))
    (q : Bundle α (fun _ => α) → Prop) (h : q z) :
    q (Bundle.mk (β := fun _ => α) z.fst z.snd) := h

theorem extra (α : Type u) (β : α → Type v) (z : Extra α β)
    (p : Extra α β → Prop) (h : p z) : p z := h
theorem wrong (α : Sort u) (p : α → Prop) (z : Wrong α p)
    (q : Wrong α p → Prop) (h : q z) : q z := h
theorem high (α : Type u) (β : α → Type v) (z : TooHigh α β)
    (p : TooHigh α β → Prop) (h : p z) : p z := h

end DependentTests
