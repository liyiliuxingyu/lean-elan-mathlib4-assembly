-- SPDX-License-Identifier: Apache-2.0
import Mathlib.Data.List.SignVariations

namespace LeanAsm.SignChanges

/-- Zero means that no nonzero input has been seen yet. -/
def scan (prev : SignType) : List SignType → Nat
  | [] => 0
  | x :: xs =>
    if x = 0 then scan prev xs
    else scan x xs + if prev = 0 ∨ prev = x then 0 else 1

private theorem fixed (x : SignType) : SignType.sign x = x := by
  cases x <;> decide

theorem scan_correct (prev : SignType) (xs : List SignType) :
    scan prev xs = (prev :: xs).signVariations := by
  induction xs generalizing prev with
  | nil => simp [scan]
  | cons x xs ih =>
    by_cases hx : x = 0
    · subst x
      simp [scan, ih]
    by_cases hp : prev = 0
    · subst prev
      simp [scan, hx, ih]
    rw [List.signVariations_cons_cons_of_ne_zero xs hp hx, fixed, fixed]
    simp [scan, hx, hp, ih]

theorem variations (xs : List SignType) : scan 0 xs = xs.signVariations := by
  rw [scan_correct, List.signVariations_zero_cons]

theorem signs_of_list {α : Type*} [Zero α] [LinearOrder α] (xs : List α) :
    scan 0 (xs.map SignType.sign) = xs.signVariations := by
  rw [variations, List.signVariations_map_sign]

def digit (n : Nat) : SignType :=
  match n % 3 with
  | 0 => .zero
  | 1 => .neg
  | _ => .pos

def decode : Nat → Nat → List SignType
  | 0, _ => []
  | n+1, k => digit k :: decode n (k / 3)

def mark : SignType → Char
  | .zero => '0'
  | .neg => '-'
  | .pos => '+'

end LeanAsm.SignChanges

open LeanAsm.SignChanges

def main : IO Unit := do
  for i in [0:6561] do
    let xs := (decode 8 i).reverse
    let want := xs.signVariations
    if scan 0 xs != want then throw <| IO.userError "mismatch"
    IO.println (String.ofList (xs.map mark) ++ " " ++ toString want)
