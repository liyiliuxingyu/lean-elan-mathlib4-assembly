-- SPDX-License-Identifier: Apache-2.0
import Mathlib

theorem swapProof (x y : Nat) : x + y = y + x := Eq.symm (Nat.add_comm y x)

def mix (x y : UInt64) : UInt64 := (x - y) * 3 + x

def main (args : List String) : IO UInt32 := do
  match args with
  | [a, b] =>
    let some x := a.toNat? | return 2
    let some y := b.toNat? | return 2
    IO.println (mix x.toUInt64 y.toUInt64)
    return 0
  | _ => return 2
