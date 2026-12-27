-- SPDX-License-Identifier: Apache-2.0
prelude
import DependentTests
set_option autoImplicit false
open DependentTests
universe u v

theorem acrossSecond (α : Type u) (β : α → Type v) (z : Bundle α β)
    (p : ∀ x, β x → Prop) (h : ∀ x y, p x y) : p z.fst z.snd :=
  DependentTests.second α β z p h
theorem acrossTotal (α : Sort u) (β : α → Sort v) (z : Total α β)
    (p : ∀ x, β x → Prop) (h : ∀ x y, p x y) : p z.fst z.snd := h z.fst z.snd
theorem acrossProof (α : Sort u) (p : α → Prop) (z : Filtered α p) : p z.val := z.property
theorem acrossEta (α : Type u) (β : α → Type v) (z : Bundle α β)
    (p : Bundle α β → Prop) (h : p z) : p (Bundle.mk z.fst z.snd) := h
theorem acrossElim (α : Sort u) (p : α → Prop) (z : Filtered α p)
    (q : Filtered α p → Prop) (h : ∀ x y, q (Filtered.mk x y)) : q z :=
  DependentTests.select α p z q h
