-- SPDX-License-Identifier: Apache-2.0
prelude
import SingletonTests
set_option autoImplicit false
open SingletonTests
universe u v

theorem acrossField (α : Sort u) (s : Unique α) (x y : α) : Same x y :=
  s.all x y
theorem acrossUse (α : Sort u) (s : Unique α) (x y : α) : Same x y :=
  SingletonTests.elim α s x y
theorem acrossRec (α : Sort u) (s : Unique α) (p : Unique α → Prop)
    (f : ∀ h, p (Unique.mk h)) : p s := SingletonTests.recursor α s p f
theorem acrossDifferent (α : Sort u) (s : Different α) (x y : α) : Alt x y :=
  SingletonTests.second α s x y
