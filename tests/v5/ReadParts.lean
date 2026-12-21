-- SPDX-License-Identifier: Apache-2.0
-- Trusted local 4.39 fixtures only. Do not give the official loader modified files.
import Lean.Environment
open Lean

private def encodeComponent (s : String) : String := Id.run do
  if s.isEmpty then return "%_"
  let mut result := ""
  for c in s.toList do
    let n := c.toNat
    if n < 32 || n == 127 || c == '%' || c == '.' || c == '#' then
      let hex := "0123456789ABCDEF".toList
      result := ((result.push '%').push hex[n / 16]!).push hex[n % 16]!
    else
      result := result.push c
  return result

private def renderName : Name → String
  | .anonymous => ""
  | .str p s => (if p.isAnonymous then "" else renderName p ++ ".") ++ encodeComponent s
  | .num p n => (if p.isAnonymous then "" else renderName p ++ ".") ++ "#" ++ toString n

private def kind : ConstantInfo → Nat
  | .axiomInfo _ => 0
  | .defnInfo _ => 1
  | .thmInfo _ => 2
  | .opaqueInfo _ => 3
  | .quotInfo _ => 4
  | .inductInfo _ => 5
  | .ctorInfo _ => 6
  | .recInfo _ => 7

private def kinds : Array String :=
  #["axiom", "definition", "theorem", "opaque", "quotient", "inductive", "constructor", "recursor"]

private def report (file : String) (onlyPublic : Bool) : IO Unit := do
  let mut paths : Array System.FilePath := #[file]
  if !onlyPublic && (← System.FilePath.pathExists (file ++ ".private")) then
    paths := (paths.push (file ++ ".server")).push (file ++ ".private")
  let data ← readModuleDataParts paths
  let some (md, _) := data.back? | throw (IO.userError "no module data")
  if md.isModule && !onlyPublic && data.size != 3 then
    throw (IO.userError "missing module parts")
  if md.constNames != md.constants.map (·.name) then
    throw (IO.userError "inconsistent names")
  let mut counts := Array.replicate 8 0
  for c in md.constants do
    let k := kind c
    counts := counts.modify k (· + 1)
    IO.println s!"stored-{kinds[k]!}\t{renderName c.name}"
  let cells := #[data.size, md.imports.size, md.constants.size] ++ counts
  IO.println ("module\t" ++ String.intercalate "\t" (cells.toList.map toString))

def main (args : List String) : IO Unit := do
  let input ← IO.getStdin
  repeat
    let path ← input.getLine
    if path.isEmpty then break
    let path := (path.dropEndWhile (fun c => c == '\n' || c == '\r')).toString
    report path (args.contains "--public")
