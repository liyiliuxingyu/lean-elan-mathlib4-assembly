-- SPDX-License-Identifier: Apache-2.0
module
prelude
public import Init.Core
@[expose] public section
set_option autoImplicit false

namespace ExtProof

-- These require no axiom.
theorem refl (a : Prop) : a = a := Eq.refl a
theorem first {a b : Prop} (h : Iff a b) : a → b := h.mp
theorem second {a b : Prop} (h : Iff a b) : b → a := h.mpr

-- Direct, nested and reused references to the single optional axiom.
theorem ext {a b : Prop} (h : a ↔ b) : a = b := propext h
theorem swap {a b : Prop} (h : a ↔ b) : b = a := propext (Iff.intro h.mpr h.mp)
theorem wrap {a b : Prop} (h : a ↔ b) : a = b := ext h
theorem reuse {a b : Prop} (h : a ↔ b) : And (a = b) (a = b) := And.intro (ext h) (ext h)
theorem same (a : Prop) : a = a := propext (Iff.intro (fun p => p) (fun p => p))
theorem composed {a b c : Prop} (ab : a ↔ b) (bc : b ↔ c) : a = c :=
  propext (Iff.intro (fun x => bc.mp (ab.mp x)) (fun y => ab.mpr (bc.mpr y)))

-- Identical declaration types alone are insufficient. This is not propext.
axiom aliasExt {a b : Prop} : (a ↔ b) → a = b
theorem other {a b : Prop} (h : a ↔ b) : a = b := aliasExt h
theorem mixed {a b : Prop} (h : a ↔ b) : And (a = b) (a = b) :=
  And.intro (ext h) (aliasExt h)

-- An additional namespace must not be discarded.
namespace Pretend
axiom propext {a b : Prop} : (a ↔ b) → a = b
theorem shadow {a b : Prop} (h : a ↔ b) : a = b := propext h
end Pretend
end ExtProof
