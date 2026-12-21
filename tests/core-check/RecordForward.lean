-- SPDX-License-Identifier: Apache-2.0
prelude
import RecordTests
set_option autoImplicit false

open RecordTests

theorem throughRecord (a b : Prop) (p : Conj a b) : b := right a b p
theorem throughDefinition (p : Prop) (h : Hidden p) : p := keep p h
theorem throughConstructor (p : Prop) (hp : p) : Wrap p := Wrap.mk hp
theorem throughUniverse.{u} (α : Sort u) (x : α) (p : α → Prop) (h : p (ident α x)) : p x := h
