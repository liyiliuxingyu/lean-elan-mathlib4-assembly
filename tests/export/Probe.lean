-- SPDX-License-Identifier: Apache-2.0
import Mathlib.Data.Bool.Basic
import Mathlib.Data.UInt

def row (x : UInt64) : IO Unit := do
  let b := x.toUInt8
  let even := (x % 2) == 0
  IO.println s!"{x} {b.toNat} {b.isASCIIAlpha} {b.isASCIIDigit} {Bool.carry even b.isASCIIUpper b.isASCIILower} {Bool.xor3 even b.isASCIIAlphanum b.isASCIIDigit}"

def main (args : List String) : IO UInt32 := do
  for s in args do
    let some n := s.toNat? | return 2
    row n.toUInt64
  return 0
