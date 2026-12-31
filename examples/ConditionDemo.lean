-- SPDX-License-Identifier: Apache-2.0
import Mathlib.Data.Bool.Basic

/- The truth table behind Mathlib's Bool.xor3 and the one-byte variant.
   This proves the equations for the model. Native execution is checked separately. -/
namespace ConditionDemo

def selectValue (modified a b c : Bool) : Bool :=
  let edx := a != b
  let eax := if edx then false else c
  if c == modified then edx else eax

theorem original (a b c : Bool) :
    selectValue false a b c = Bool.xor3 a b c := by
  cases a <;> cases b <;> cases c <;> rfl

theorem experiment (a b c : Bool) :
    selectValue true a b c = ((a != b) && c) := by
  cases a <;> cases b <;> cases c <;> rfl

def row (i : Nat) : Bool × Bool :=
  let a := i / 4 == 1
  let b := i / 2 % 2 == 1
  let c := i % 2 == 1
  (Bool.xor3 a b c, selectValue true a b c)

def bit (b : Bool) : Nat := if b then 1 else 0

def showRow (i : Nat) : IO Unit := do
  let (x, y) := row i
  IO.println s!"{i} {i / 4}{i / 2 % 2}{i % 2} {bit x} {bit y}"

end ConditionDemo

open ConditionDemo

def main (args : List String) : IO UInt32 := do
  if !args.isEmpty then
    for s in args do
      let some i := s.toNat? | return 2
      if i >= 8 then return 2
      showRow i
    return 0
  IO.println "i abc original modified"
  let mut left := 0
  let mut right := 0
  for i in [:8] do
    let (x, y) := row i
    showRow i
    left := left + bit x * 2^i
    right := right + bit y * 2^i
  IO.println s!"masks {left} {right}"
  return 0
