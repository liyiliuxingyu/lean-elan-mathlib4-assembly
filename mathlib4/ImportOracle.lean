-- SPDX-License-Identifier: Apache-2.0
import Lean

open Lean

/-- Emit the direct imports that the pinned Lean runtime read from a module. -/
def main (args : List String) : IO UInt32 := do
  let [file] := args | return 2
  let (data, _) ← readModuleData file
  let out ← IO.getStdout
  for dep in data.imports do
    let kind := if dep.runtimeOnly then "runtime-only" else "import"
    let path := (modToFilePath "." dep.module "olean").toString
    unless path.startsWith "./" do
      throw <| IO.userError s!"unexpected path {path}"
    out.putStrLn s!"{kind}\t{path.drop 2}"
  out.flush
  return 0
