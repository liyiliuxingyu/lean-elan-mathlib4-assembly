-- SPDX-License-Identifier: Apache-2.0
import Mathlib

open Finset

theorem row_total (n : ℕ) : (∑ k ∈ range (n + 1), n.choose k) = 2 ^ n :=
  Nat.sum_range_choose n

def showRow (n : Nat) : IO Bool := do
  let values := (List.range (n + 1)).map (fun k => n.choose k)
  let total := values.sum
  IO.println s!"{n} | {String.intercalate " " (values.map toString)} | sum = {total} | 2^{n} = {2 ^ n}"
  return total == 2 ^ n

def main (args : List String) : IO UInt32 := do
  let numbers := if args.isEmpty then ["0", "1", "5", "8", "12"] else args
  for text in numbers do
    let some n := text.toNat? | return 2
    if n > 18 then
      IO.eprintln "Choose a row between 0 and 18."
      return 2
    if !(← showRow n) then return 1
  return 0
