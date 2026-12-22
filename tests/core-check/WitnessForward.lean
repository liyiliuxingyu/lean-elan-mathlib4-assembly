-- SPDX-License-Identifier: Apache-2.0
prelude
import WitnessTests
set_option autoImplicit false
open WitnessTests
universe u v

theorem acrossWitness (α : Sort u) (p : α → Prop) (h : SomeCase p) : Has α := forget α p h
theorem acrossMap (α : Sort u) (β : Sort v) (h : Has α) (f : α → β) : Has β := map α β h f
theorem acrossPack (α : Sort u) (p : α → Prop) (x : α) (hx : p x) : SomeCase p := pack α p x hx
