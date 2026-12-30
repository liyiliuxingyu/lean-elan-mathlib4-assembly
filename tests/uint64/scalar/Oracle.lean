-- SPDX-License-Identifier: Apache-2.0
import Mathlib.Data.UInt

def mark (b : Bool) : String :=
  if b then "1" else "0"

def main : IO Unit := do
  for n in [0:256] do
    let b := n.toUInt8
    IO.println (String.intercalate " "
      [toString n, mark b.isASCIIUpper, mark b.isASCIILower, mark b.isASCIIAlpha,
       mark b.isASCIIDigit, mark b.isASCIIAlphanum, toString b.toChar.toNat])
