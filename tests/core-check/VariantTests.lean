-- SPDX-License-Identifier: Apache-2.0
prelude
set_option autoImplicit false
namespace VariantTests
universe u v w

inductive Maybe (α : Type u) where
  | none
  | some (a : α)
inductive Chain (α : Type u) where
  | nil
  | cons (x : α) (xs : Chain α)
inductive Other (α : Type u) where
  | nil
  | cons (x : α) (xs : Other α)
inductive Either.{r,s} (α : Type r) (β : Type s) where
  | left (x : α)
  | right (y : β)
inductive Choice.{r,s} (α : Sort r) (β : Sort s) : Sort (max 1 r s) where
  | left (x : α)
  | right (y : β)

inductive Alternate.{r,s} (α : Sort r) (β : Sort s) : Sort (max (max 1 r) s) where
  | left (x : α)
  | right (y : β)

inductive Swapped (α : Type u) (β : Type v) where
  | left (x : β)
  | right (y : α)
inductive Reverse (α : Type u) where
  | nil
  | cons (xs : Reverse α) (x : α)
inductive Tree (α : Type u) where
  | nil
  | fork (x : α) (l r : Tree α)
inductive Extra (α : Type u) where
  | none
  | some (a : α)
  | more (a : α)
inductive Higher (α : Type u) : Type (u+1) where
  | none
  | some (a : α)

theorem optional (α : Type u) (z : Maybe α) (p : Maybe α → Prop)
    (n : p Maybe.none) (s : ∀ a, p (Maybe.some a)) : p z :=
  Maybe.rec (motive := p) n s z
theorem absent (α : Type u) (x : α) (p : α → Prop) (h : p x) :
    p (Maybe.rec (motive := fun _ : Maybe α => α) x (fun y => y) Maybe.none) := h
theorem present (α : Type u) (x y : α) (p : α → Prop) (h : p y) :
    p (Maybe.rec (motive := fun _ => α) x (fun z => z) (Maybe.some y)) := h
theorem seqInd (α : Type u) (xs : Chain α) (p : Chain α → Prop)
    (n : p Chain.nil) (c : ∀ x ys, p ys → p (Chain.cons x ys)) : p xs :=
  Chain.rec (motive := p) n c xs
theorem other (α : Type u) (xs : Other α) (p : Other α → Prop)
    (n : p Other.nil) (c : ∀ x ys, p ys → p (Other.cons x ys)) : p xs :=
  Other.rec (motive := p) n c xs
theorem empty (α : Type u) (x : α) (p : α → Prop) (h : p x) :
    p (Chain.rec (motive := fun _ : Chain α => α) x (fun y _ _ => y) Chain.nil) := h
theorem head (α : Type u) (x y : α) (xs : Chain α) (p : α → Prop) (h : p y) :
    p (Chain.rec (motive := fun _ => α) x (fun z _ _ => z) (Chain.cons y xs)) := h
theorem tail (α : Type u) (x : α) (xs : Chain α) (p : Chain α → Prop) (h : p xs) :
    p (Chain.rec (motive := fun _ => Chain α) Chain.nil
       (fun _ ys _ => ys) (Chain.cons x xs)) := h
theorem fold (α : Type u) (x y z : α) (p : α → Prop) (h : p x) :
    p (Chain.rec (motive := fun _ => α) x (fun _ _ r => r)
       (Chain.cons y (Chain.cons z Chain.nil))) := h
theorem mapped (α : Type u) (β : Type v) (f : α → β → β) (b : β)
    (x y : α) (p : β → Prop) (h : p (f x (f y b))) :
    p (Chain.rec (motive := fun _ => β) b (fun z _ r => f z r)
       (Chain.cons x (Chain.cons y Chain.nil))) := h
theorem neutral (α : Type u) (z : α) (xs : Chain α) (p : α → Prop)
    (h : p (Chain.rec (motive := fun _ => α) z (fun _ _ r => r) xs)) :
    p (Chain.rec (motive := fun _ => α) z (fun _ _ r => r) (Chain.cons z xs)) := h
theorem nested (α : Type u) (x y : α) (p : α → Prop) (h : p y) :
    p (Maybe.rec (motive := fun _ => α) x (fun z => z)
       (Chain.rec (motive := fun _ => Maybe α) Maybe.none
       (fun z _ _ => Maybe.some z) (Chain.cons y Chain.nil))) := h
theorem split (α : Type u) (β : Type v) (z : Either α β) (p : Either α β → Prop)
    (l : ∀ x, p (Either.left x)) (r : ∀ y, p (Either.right y)) : p z :=
  Either.rec (motive := p) l r z
theorem left (α : Type u) (β : Type v) (x : α) (f : β → α) (p : α → Prop) (h : p x) :
    p (Either.rec (motive := fun _ => α) (fun a => a) f (Either.left x)) := h
theorem right (α : Type u) (β : Type v) (y : β) (f : α → β) (p : β → Prop) (h : p y) :
    p (Either.rec (motive := fun _ => β) f (fun b => b) (Either.right y)) := h
theorem same (α : Type u) (a : α) (f : α → α) (p : α → Prop) (h : p (f a)) :
    p (Either.rec (motive := fun _ => α) (fun z => z) f (Either.right a)) := h
theorem general (α : Sort u) (β : Sort v) (z : Choice α β) (p : Choice α β → Prop)
    (l : ∀ x, p (Choice.left x)) (r : ∀ y, p (Choice.right y)) : p z :=
  Choice.rec (motive := p) l r z
theorem proofLeft (p q : Prop) (a : p) (f : q → p) : p :=
  Choice.rec (motive := fun _ => p) (fun h => h) f (Choice.left a)
theorem proofRight (p : Prop) (β : Type v) (y : β) (f : p → β) (q : β → Prop) (h : q y) :
    q (Choice.rec (motive := fun _ => β) f (fun b => b) (Choice.right y)) := h
theorem multi (α : Type u) (β : Type v) (γ : Type w) (x : α) (f : β → α) (g : γ → α)
    (p : α → Prop) (h : p x) :
    p (Either.rec (motive := fun _ => α) (fun a => a) f (Either.left
       (Either.rec (motive := fun _ => α) (fun a => a) g (Either.left x)))) := h
theorem paired (α : Type u) (x : α) (xs : Chain α) (ys : Other α) (p : α → Prop) (h : p x) :
    p (Other.rec (motive := fun _ => α) x (fun a _ _ => a)
       (Other.cons (Chain.rec (motive := fun _ => α) x (fun a _ _ => a)
       (Chain.cons x xs)) ys)) := h

theorem alternate (α : Sort u) (β : Sort v) (z : Alternate α β) (p : Alternate α β → Prop)
    (l : ∀ x, p (Alternate.left x)) (r : ∀ y, p (Alternate.right y)) : p z :=
  Alternate.rec (motive := p) l r z

-- Each pair keeps both proofs in scope. A mutation substitutes the other proof.
theorem useHead (α : Type u) (x y : α) (p : α → Prop) (_hx : p x) (hy : p y) :
    p (Chain.rec (motive := fun _ => α) x (fun a _ _ => a) (Chain.cons y Chain.nil)) := hy
theorem useBase (α : Type u) (x y : α) (p : α → Prop) (hx : p x) (_hy : p y) :
    p (Chain.rec (motive := fun _ => α) x (fun _ _ r => r) (Chain.cons y Chain.nil)) := hx
theorem stuck (α : Type u) (xs : Chain α) (x : α) (p : α → Prop)
    (_h : p x) (h : p (Chain.rec (motive := fun _ => α) x (fun _ _ r => r) xs)) :
    p (Chain.rec (motive := fun _ => α) x (fun _ _ r => r) xs) := h
theorem useLeft (α : Type u) (x y : α) (p : α → Prop) (hx : p x) (_hy : p y) :
    p (Either.rec (motive := fun _ : Either α α => α) (fun a => a) (fun _ => y)
       (Either.left x)) := hx
theorem useRight (α : Type u) (x y : α) (p : α → Prop) (_hx : p x) (hy : p y) :
    p (Either.rec (motive := fun _ : Either α α => α) (fun _ => x) (fun a => a)
       (Either.right y)) := hy
theorem useNone (α : Type u) (x y : α) (p : α → Prop) (hx : p x) (_hy : p y) :
    p (Maybe.rec (motive := fun _ : Maybe α => α) x (fun _ => y) Maybe.none) := hx
theorem useSome (α : Type u) (x y : α) (p : α → Prop) (_hx : p x) (hy : p y) :
    p (Maybe.rec (motive := fun _ : Maybe α => α) x (fun a => a) (Maybe.some y)) := hy
theorem swapped (α : Type u) (β : Type v) (x : Swapped α β)
    (p : Swapped α β → Prop) (h : p x) : p x := h
theorem reversed (α : Type u) (xs : Reverse α) (p : Reverse α → Prop) (h : p xs) : p xs := h
theorem tree (α : Type u) (xs : Tree α) (p : Tree α → Prop) (h : p xs) : p xs := h
theorem extra (α : Type u) (z : Extra α) (p : Extra α → Prop) (h : p z) : p z := h
theorem high (α : Type u) (z : Higher α) (p : Higher α → Prop) (h : p z) : p z := h

end VariantTests
