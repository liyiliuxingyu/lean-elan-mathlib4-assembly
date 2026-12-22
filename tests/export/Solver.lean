-- SPDX-License-Identifier: Apache-2.0
import Lean.Cadical

open Lean.Cadical

def main : IO UInt32 := do
  let s ← Solver.new
  -- Exactly one of the first two variables is true.
  s.clause (.ofLiterals [(0, true), (1, true)])
  s.clause (.ofLiterals [(0, false), (1, false)])
  s.assume 0 true
  s.assume 1 true
  let both ← s.solve
  if both != .unsatisfiable then return 1
  -- Assumptions apply only to the preceding solve call.
  s.assume 0 true
  let first ← s.solve
  if first != .satisfiable then return 2
  if !(← s.val 0) || (← s.val 1) then return 3
  s.assume 0 false
  let second ← s.solve
  if second != .satisfiable then return 4
  if (← s.val 0) || !(← s.val 1) then return 5
  s.clause (.ofLiterals [])
  let last ← s.solve
  if last != .unsatisfiable then return 6
  IO.println s!"{both} {first} {second} {last}"
  return 0
