-- SPDX-License-Identifier: Apache-2.0
import Lean
import Std
import Lake

theorem boot_add (n : Nat) : n + 42 = 42 + n := Nat.add_comm _ _

def main (args : List String) : IO UInt32 := do
  let [arg] := args | return 2
  let some n := arg.toNat? | return 2
  IO.println (n + 42)
  return 0
