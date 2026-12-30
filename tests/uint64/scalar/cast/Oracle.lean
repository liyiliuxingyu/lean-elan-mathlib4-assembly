-- SPDX-License-Identifier: Apache-2.0
import Mathlib.Tactic.DepRewrite

open Mathlib.Tactic.DepRewrite

namespace LeanAsm.Cast

/-- The branch in the compiled helper distinguishes zero from nonzero. -/
def decode (x : UInt8) : CastMode :=
  if x = 0 then .proofs else .all

def readBit (x : UInt8) : Nat :=
  if x = 0 then 0 else 1

theorem helper (x : UInt8) : (decode x).toNat = readBit x := by
  unfold decode readBit
  split <;> rfl

theorem compare_correct (x y : UInt8) :
    decide (decode x ≤ decode y) = decide (readBit x ≤ readBit y) := by
  change decide ((decode x).toNat ≤ (decode y).toNat) = _
  rw [helper, helper]

theorem modes (a b : CastMode) :
    decide (a ≤ b) = (match a, b with
      | .all, .proofs => false
      | _, _ => true) := by
  cases a <;> cases b <;> decide

end LeanAsm.Cast

def main : IO Unit := do
  for a in [CastMode.proofs, CastMode.all] do
    for b in [CastMode.proofs, CastMode.all] do
      IO.println s!"{a.toNat} {b.toNat} {if decide (a ≤ b) then 1 else 0}"
