-- SPDX-License-Identifier: Apache-2.0
prelude
set_option autoImplicit false
namespace WitnessTests
universe u v

inductive Has (α : Sort u) : Prop where
  | intro (a : α) : Has α

inductive Other (α : Sort u) : Prop where
  | intro (a : α) : Other α

inductive SomeCase {α : Sort u} (p : α → Prop) : Prop where
  | intro (a : α) (hp : p a) : SomeCase p

inductive Extra {α : Sort u} (p : α → Prop) : Prop where
  | intro (a : α) (hp : p a) (hq : p a) : Extra p

theorem make (α : Sort u) (x : α) : Has α := Has.intro x
theorem alt (α : Sort u) (x : α) : Other α := Other.intro x
theorem pack (α : Sort u) (p : α → Prop) (x : α) (hx : p x) : SomeCase p :=
  SomeCase.intro x hx
theorem extra (α : Sort u) (p : α → Prop) (x : α) (hx : p x) : Extra p :=
  Extra.intro x hx hx
theorem lift (α : Sort u) (x : α) : Has (Has α) := Has.intro (make α x)
theorem map (α : Sort u) (β : Sort v) (h : Has α) (f : α → β) : Has β :=
  Has.rec (motive := fun _ => Has β) (fun a => Has.intro (f a)) h
theorem preserve (α : Sort u) (r : Has α → Prop)
    (f : ∀ a : α, r (Has.intro a)) (h : Has α) : r h :=
  Has.rec (motive := r) f h
theorem eliminate (α : Sort u) (p : α → Prop) (q : Prop)
    (f : ∀ a : α, p a → q) (h : SomeCase p) : q :=
  SomeCase.rec (motive := fun _ => q) f h
theorem dep (α : Sort u) (p : α → Prop) (r : SomeCase p → Prop)
    (f : ∀ (a : α) (ha : p a), r (SomeCase.intro a ha)) (h : SomeCase p) : r h :=
  SomeCase.rec (motive := r) f h
theorem forget (α : Sort u) (p : α → Prop) (h : SomeCase p) : Has α :=
  eliminate α p (Has α) (fun a _ => Has.intro a) h

theorem oneBeta (α : Sort u) (x : α) (q : Prop) (f : α → q) (r : q → Prop) (z : r (f x)) :
    r (Has.rec (motive := fun _ => q) f (Has.intro x)) := z

theorem twoBeta (α : Sort u) (p : α → Prop) (x : α) (hx : p x)
    (q : Prop) (f : ∀ a, p a → q) (r : q → Prop) (z : r (f x hx)) :
    r (SomeCase.rec (motive := fun _ => q) f (SomeCase.intro x hx)) := z

end WitnessTests
