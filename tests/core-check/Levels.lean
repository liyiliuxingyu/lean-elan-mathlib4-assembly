-- SPDX-License-Identifier: Apache-2.0
-- Test oracle for the pinned 4.39 SDK. No Lean code is linked to the driver.
import Lean.Level
open Lean

private def compareRow (line : String) : Option Bool := do
  let mut xs : List Level := []
  for c in line.toList do
    match c with
    | '0' => xs := .zero :: xs
    | '+' =>
      let x :: rest := xs | none
      xs := .succ x :: rest
    | 'i' | 'm' =>
      let y :: x :: rest := xs | none
      xs := (if c == 'i' then Level.imax x y else Level.max x y) :: rest
    | _ =>
      guard ('a' ≤ c && c ≤ 'h')
      xs := .param (.num .anonymous (c.toNat - 'a'.toNat)) :: xs
  let [y, x] := xs | none
  return x.isEquiv y

def main : IO Unit := do
  let input ← (← IO.getStdin).readToEnd
  let mut result := ""
  for line in input.splitOn "\n" do
    unless line.isEmpty do
      let some equivalent := compareRow line | throw (IO.userError s!"bad input {line}")
      result := result.push (if equivalent then '1' else '0')
  IO.print result
