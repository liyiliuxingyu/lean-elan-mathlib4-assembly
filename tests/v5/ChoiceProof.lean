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
end ChoiceProof
