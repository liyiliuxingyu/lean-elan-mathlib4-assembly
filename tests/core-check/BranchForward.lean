-- SPDX-License-Identifier: Apache-2.0
prelude
import BranchTests
set_option autoImplicit false
open BranchTests

theorem flipChoice (p q : Prop) (h : Choice p q) : Choice q p := swap p q h
theorem useSignal (p : Signal → Prop) (x : Signal) (a : p Signal.low) (b : p Signal.high) : p x :=
  signal p x a b
theorem useHigh.{u} (α : Sort u) (a b : α) (p : α → Prop) (hb : p b) :
    p (select α a b Signal.high) := hb
