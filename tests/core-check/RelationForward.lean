-- SPDX-License-Identifier: Apache-2.0
prelude
import RelationTests
set_option autoImplicit false
open RelationTests

theorem reverse.{u} (α : Sort u) (x y : α) (h : Same x y) : Same y x :=
  Same.rec (motive := fun z _ => Same z x) Same.base h
theorem chained.{u} (α : Sort u) (x y z : α) (h : Same x y) (k : Same y z) : Same z x :=
  reverse α x z (RelationTests.trans α x y z h k)
theorem backward (p q : Prop) (h : Both p q) (hq : q) : p := h.back hq
theorem forwardTransport.{u} (α : Sort u) (x y : α) (p : α → Prop)
    (px : p x) (h : Same x y) : p y := RelationTests.transport α x y p px h
