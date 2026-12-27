-- SPDX-License-Identifier: Apache-2.0
prelude
import NullaryTests
set_option autoImplicit false
open NullaryTests
universe u v

theorem acrossEmpty (z : Zero.{u}) (p : Zero.{u} → Prop) : p z :=
  eliminate z p
theorem acrossUnique (x : One.{u}) (p : One.{u} → Prop) (h : p One.star) : p x :=
  dependent x p h
theorem acrossMono (x : Single) (p : Single → Prop) (h : p Single.tip) : p x :=
  mono x p h
theorem acrossEta (x y : One.{u}) (p : One.{u} → Prop) (h : p x) : p y := h
theorem acrossBeta (α : Sort v) (a : α) (p : α → Prop) (h : p a) :
    p (One.rec (motive := fun _ => α) a One.star.{u}) := data.{u,v} α a p h
