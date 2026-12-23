-- SPDX-License-Identifier: Apache-2.0

theorem sum_commutes (n : Nat) : 42 + n = n + 42 := Nat.add_comm 42 n

def main (args : List String) : IO UInt32 := do
  let [arg] := args | return 2
  let some n := arg.toNat? | return 2
  IO.println System.Platform.target
  IO.println System.Platform.isWindows
  IO.println System.Platform.isLinux
  IO.println (n + 42)
  return 0
