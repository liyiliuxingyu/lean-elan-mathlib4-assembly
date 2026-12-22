-- SPDX-License-Identifier: Apache-2.0
prelude
import DecisionTests
set_option autoImplicit false
open DecisionTests

theorem acrossFlag (p : Prop) (a : Answer p) : Reflect a.flag p := a.valid
theorem acrossChoice (p : Prop) (r : Choice p → Prop)
    (n : ∀ a, r (Choice.no a)) (y : ∀ a, r (Choice.yes a)) (d : Choice p) : r d :=
  DecisionTests.cases p r n y d
theorem acrossRecord (p : Prop) (r : Answer p → Prop)
    (f : ∀ b h, r (Answer.mk b h)) (a : Answer p) : r a :=
  depends p r f a
