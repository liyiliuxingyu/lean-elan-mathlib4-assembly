-- SPDX-License-Identifier: Apache-2.0
import Mathlib.Data.Bool.Basic

namespace LeanAsm

theorem bit_correct : ∀ x y c : Bool,
    (Bool.xor3 x y c).toNat + 2 * (Bool.carry x y c).toNat =
      x.toNat + y.toNat + c.toNat := by decide

def low (x : Nat) : Bool := decide (x % 2 = 1)

theorem low_correct (x : Nat) : (low x).toNat = x % 2 := by
  have h : x % 2 = 0 ∨ x % 2 = 1 := by omega
  rcases h with e | e <;> simp [low, e]

/-- The last carry is the extra high bit. Process low bits first. -/
def ripple : Nat → Nat → Nat → Bool → Nat
  | 0, _, _, c => c.toNat
  | n+1, x, y, c =>
      (Bool.xor3 (low x) (low y) c).toNat +
        2 * ripple n (x / 2) (y / 2) (Bool.carry (low x) (low y) c)

theorem ripple_correct (n x y : Nat) (c : Bool) (hx : x < 2^n) (hy : y < 2^n) :
    ripple n x y c = x + y + c.toNat := by
  induction n generalizing x y c with
  | zero =>
    simp only [Nat.pow_zero] at hx hy
    simp only [ripple]
    omega
  | succ n ih =>
    rw [Nat.pow_succ] at hx hy
    rw [ripple, ih _ _ _ (by omega) (by omega)]
    have h := bit_correct (low x) (low y) c
    rw [low_correct, low_correct] at h
    omega

end LeanAsm

def main : IO Unit := do
  for x in [0:256] do
    let mut block := ""
    for y in [0:256] do
      for c in [false, true] do
        let z := LeanAsm.ripple 8 x y c
        if z != x + y + c.toNat then
          throw <| IO.userError "unexpected sum"
        block := block ++ toString (z % 256) ++ " " ++ toString (z / 256) ++ "\n"
    IO.print block
