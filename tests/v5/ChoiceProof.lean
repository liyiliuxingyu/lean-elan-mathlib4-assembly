-- SPDX-License-Identifier: Apache-2.0
module
prelude
public section
set_option autoImplicit false

namespace ChoiceProof
theorem left (p q : Prop) (hp : p) (_hq : q) : p := hp
theorem right (p q : Prop) (_hp : p) (hq : q) : q := hq
theorem restore (p q : Prop) (hp : p) (hq : q) : p := left p q hp hq
theorem dependent.{u} (α : Sort u) (P : α → Prop) (x : α) (h : P x) : P x := h
private theorem internal (a : Prop) (h : a) : a := h
theorem usesPrivate (a : Prop) (h : a) : a := internal a h
axiom assumed (p : Prop) : p
theorem usesAssumption (p : Prop) : p := assumed p

-- The applications require conversion of open levels, even though the
-- proofs themselves are just references to a hypothesis.
set_option linter.checkUnivs false
theorem commute.{u,v} (P : Sort (max u v) → Prop) (x : Sort (max v u)) (h : P x) : P x := h
theorem distribute.{u,v} (P : Sort ((max u v) + 1) → Prop)
    (x : Sort (max (u + 1) (v + 1))) (h : P x) : P x := h
theorem absorb.{u,v} (P : Sort (max u (max v (u + 1))) → Prop)
    (x : Sort (max v (u + 1))) (h : P x) : P x := h
theorem nested.{u,v,w} (P : Sort (imax u (imax v w)) → Prop)
    (x : Sort (imax (max u v) w)) (h : P x) : P x := h
theorem branch.{u,v,w} (P : Sort (imax u (max v w)) → Prop)
    (x : Sort (max (imax u v) (imax u w))) (h : P x) : P x := h
theorem positive.{u,v} (P : Sort (imax u (v + 1)) → Prop)
    (x : Sort (max u (v + 1))) (h : P x) : P x := h
end ChoiceProof
