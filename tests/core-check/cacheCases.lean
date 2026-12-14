-- SPDX-License-Identifier: Apache-2.0
set_option autoImplicit false

namespace CacheCore

theorem keep (p : Prop) (h : p) : p := h

theorem first {p q : Prop} (hp : p) (_hq : q) : p := hp

theorem apply (p q : Prop) (f : p → q) (h : p) : q := f h

theorem compose {p q r : Prop} (g : q → r) (f : p → q) : p → r :=
  fun hp => g (f hp)

theorem localStep (p q : Prop) (hp : p) (f : p → q) : q :=
  let hq : q := f hp
  hq

theorem betaArg (p q : Prop) (hp : p) (f : p → q) : q :=
  (fun a : p => f a) hp

theorem dependent (α : Type) (P : α → Prop) (x : α) (h : ∀ y, P y) : P x := h x

theorem higher (α : Type 1) (P : α → Prop) (x : α) (h : P x) : P x := h

theorem usesPrior (p : Prop) (h : p) : p := keep p h

theorem usesNested (p : Prop) (h : p) : p := usesPrior p h

theorem usesTwice (p : Prop) (h : p) : p := usesNested p (usesNested p h)

theorem usesTrue : True := True.intro

theorem abstractLevel.{u} {α : Sort u} (P : α → Prop) (x : α) (h : P x) : P x := h

theorem usesLevel.{u} {α : Sort u} (P : α → Prop) (x : α) (h : P x) : P x :=
  abstractLevel.{u} P x h

theorem usesNumeric {α : Type} (P : α → Prop) (x : α) (h : P x) : P x :=
  abstractLevel.{1} P x h

theorem twoLevels.{u,v} (α : Sort u) (β : Sort v) (P : α → β → Prop)
    (x : α) (y : β) (h : P x y) : P x y := h

theorem usesPerm.{u,v} (α : Sort v) (β : Sort u) (P : α → β → Prop)
    (x : α) (y : β) (h : P x y) : P x y := twoLevels.{v,u} α β P x y h

theorem usesEqual (α β : Type) (P : α → β → Prop)
    (x : α) (y : β) (h : P x y) : P x y := twoLevels.{1,1} α β P x y h

def notTheorem (p : Prop) (h : p) : p := h

end CacheCore
