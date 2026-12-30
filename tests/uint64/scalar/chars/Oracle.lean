-- SPDX-License-Identifier: Apache-2.0
module
import all Mathlib.Tactic.Linter.TextBased.UnicodeLinter

open Mathlib.Linter.TextBased.UnicodeLinter
namespace LeanAsm.Chars

/-- The five array lookups may share a single membership test. -/
theorem combine (c : Char) :
    isAllowedCharacter c =
      (ASCII.allowed c ||
       (withVSCodeAbbrev ++ othersInMathlib ++ emojis ++ nonEmojis ++ unrestricted).contains c ||
       c == UnicodeVariant.emoji || c == UnicodeVariant.text) := by
  simp only [isAllowedCharacter, Array.contains_append, Bool.or_assoc]

theorem ascii (c : Char) :
    ASCII.allowed c = (#[' ', '\n'].contains c || (0x21 ≤ c.toNat && c.toNat ≤ 0x7e)) := by
  rfl

def bits (c : Char) : Nat :=
  (if ASCII.allowedWhitespace c then 1 else 0) +
  (if ASCII.printable c then 2 else 0) +
  (if ASCII.allowed c then 4 else 0) +
  (if isAllowedCharacter c then 8 else 0)

end LeanAsm.Chars

/-- Only valid Unicode scalar values reach the original Lean functions.
    Omitted rows have all four answers false. -/
public def main : IO Unit := do
  let mut seen := 0
  let mut hits := 0
  for n in [0:0x110000] do
    if n < 0xd800 || 0xdfff < n then
      let c := Char.ofNat n
      if c.toNat != n then throw <| IO.userError "wrong scalar conversion"
      let m := LeanAsm.Chars.bits c
      seen := seen + 1
      if m != 0 then
        hits := hits + 1
        IO.println s!"{n} {m}"
  IO.println s!"total {seen} {hits}"
