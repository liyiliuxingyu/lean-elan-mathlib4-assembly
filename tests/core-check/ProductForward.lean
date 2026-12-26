-- SPDX-License-Identifier: Apache-2.0
prelude
import ProductTests
set_option autoImplicit false
open ProductTests
universe u v

theorem acrossPair (α : Type u) (β : Type v) (z : Pair α β)
    (p : β → Prop) (h : ∀ a, p a) : p z.snd := h z.snd
theorem acrossUse (α : Sort u) (β : Sort v) (z : Both α β)
    (p : α → β → Prop) (h : ∀ a b, p a b) : p z.left z.right :=
  ProductTests.useBoth α β z p h
theorem acrossBox (α : Sort u) (z : Box α) (p : α → Prop)
    (h : ∀ a, p a) : p z.down := h z.down
theorem acrossEta (α : Type u) (β : Type v) (z : Pair α β)
    (p : Pair α β → Prop) (h : p z) : p (Pair.mk z.fst z.snd) := h
theorem acrossRec (α : Type u) (β : Type v) (z : Pair α β)
    (p : Pair α β → Prop) (h : ∀ a b, p (Pair.mk a b)) : p z :=
  ProductTests.recursor α β z p h
