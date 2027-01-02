-- SPDX-License-Identifier: Apache-2.0
import Mathlib

/-- Deliberately bind the four-argument entry from the pinned Mathlib build.
The proof below uses the definition. The native caller uses this exact symbol. -/
@[extern "lp_mathlib_translate___redArg", noinline, nospecialize]
def shiftValue (inst : AddCommGroup ℤ) (a : ℤ) (f : ℤ → ℤ) (x : ℤ) : ℤ :=
  letI := inst
  translate a f x

def square (t : ℤ) : ℤ := t * t

theorem translated_square (a x : ℤ) :
    shiftValue inferInstance a square x = (x - a) ^ 2 := by
  rw [shiftValue, translate_apply, square, pow_two]

def evaluatePair (a x : ℤ) : IO UInt32 := do
  if a.natAbs > 23170 || x.natAbs > 23170 then return 2
  let y := shiftValue inferInstance a square x
  if y != (x - a) ^ 2 then return 1
  IO.println s!"a = {a}, x = {x}, (x-a)^2 = {y}"
  return 0

def runPairs : List String → IO UInt32
  | [] => pure 0
  | [_] => pure 2
  | a :: x :: rest => do
      let some a := a.toInt? | return 2
      let some x := x.toInt? | return 2
      let code ← evaluatePair a x
      if code != 0 then return code
      runPairs rest

def main (args : List String) : IO UInt32 :=
  runPairs (if args.isEmpty then ["3", "13", "5", "2", "-4", "7", "0", "0", "23170", "-23170"] else args)
