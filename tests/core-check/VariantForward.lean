-- SPDX-License-Identifier: Apache-2.0
prelude
import VariantTests
set_option autoImplicit false
open VariantTests
universe u v

theorem acrossMaybe (α : Type u) (z : Maybe α) (p : Maybe α → Prop)
    (n : p Maybe.none) (s : ∀ a, p (Maybe.some a)) : p z :=
  VariantTests.optional α z p n s
theorem acrossChain (α : Type u) (xs : Chain α) (p : Chain α → Prop)
    (n : p Chain.nil) (c : ∀ x ys, p ys → p (Chain.cons x ys)) : p xs :=
  Chain.rec (motive := p) n c xs
theorem acrossFold (α : Type u) (x y z : α) (p : α → Prop) (h : p x) :
    p (Chain.rec (motive := fun _ => α) x (fun _ _ r => r)
       (Chain.cons y (Chain.cons z Chain.nil))) := VariantTests.fold α x y z p h
theorem acrossEither (α : Type u) (β : Type v) (z : Either α β) (p : Either α β → Prop)
    (l : ∀ x, p (Either.left x)) (r : ∀ y, p (Either.right y)) : p z :=
  VariantTests.split α β z p l r
theorem acrossChoice (p : Prop) (β : Type v) (y : β) (f : p → β) (q : β → Prop) (h : q y) :
    q (Choice.rec (motive := fun _ => β) f (fun b => b) (Choice.right y)) := h
