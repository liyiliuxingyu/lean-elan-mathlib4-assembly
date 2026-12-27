-- SPDX-License-Identifier: Apache-2.0
prelude
import PeanoTests
set_option autoImplicit false
open PeanoTests

theorem importedStep.{u} (α : Sort u) (z : α) (s : Count → α → α) (n : Count)
    (p : α → Prop) (h : p (s n (fold α z s n))) : p (fold α z s (Count.succ n)) :=
  step α z s n p h
theorem importedInduction (p : Count → Prop) (z : p Count.zero)
    (s : ∀ i, p i → p (Count.succ i)) (n : Count) : p n :=
  induction p z s n
theorem importedPrior (p : Count → Prop) (n : Count) (h : p n) :
    p (prior (Count.succ n)) := h
theorem importedSucc (p : Count → Prop) (z : p Count.zero)
    (s : ∀ i, p i → p (Count.succ i)) (n : Count) : p n :=
  Count.rec (motive := p) z s n
