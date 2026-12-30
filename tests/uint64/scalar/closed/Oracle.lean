-- SPDX-License-Identifier: Apache-2.0
import Mathlib.Basic.Sign.Defs
-- This archive tests the original, deprecated parser and its exact exported C.
import ProofWidgets.Data.Html.Jsx -- deprecated_module: ignore

namespace LeanAsm.Closed

def code : Ordering → Nat
  | .lt => 0
  | .eq => 1
  | .gt => 2

def comparison (a b : SignType) : Nat :=
  if a ≤ b then (if b ≤ a then 1 else 0) else 2

theorem compare_cases (a b : SignType) : code (compare a b) = comparison a b := by
  cases a <;> cases b <;> decide

theorem reduce (ab ba : Bool) :
    (if ab && !ba then 0 else if ab && ba then 1 else 2) =
      (if ab then (if ba then 1 else 0) else 2) := by
  cases ab <;> cases ba <;> rfl

end LeanAsm.Closed

def main : IO Unit := do
  let signs : Array SignType := #[.zero, .neg, .pos]
  for i in [0:3] do
    for j in [0:3] do
      let result := LeanAsm.Closed.code (compare signs[i]! signs[j]!)
      IO.println s!"{i} {j} {result}"
  let mut count := 0
  let mut denied := 0
  for n in [0:0x110000] do
    if n < 0xd800 || 0xdfff < n then
      let c := Char.ofNat n
      if n != c.toNat then throw <| IO.userError "unexpected character"
      if ProofWidgets.Jsx.jsxTextForbidden.contains c then
        IO.println s!"{n} 0"
        denied := denied + 1
      count := count + 1
  IO.println s!"total {count} {denied}"
