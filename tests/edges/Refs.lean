-- SPDX-License-Identifier: Apache-2.0
module
import Lean.Util.FoldConsts
import Lean.Util.Path
import Lean.Environment
open Lean

-- Oracle for the pinned six-module sample. String components of that sample
-- contain no control characters other than those handled below.
private def encode (s : String) : String :=
  if s.isEmpty then "%_" else
    let t := ((s.replace "%" "%25").replace "." "%2E").replace "#" "%23"
    ((t.replace "\t" "%09").replace "\r" "%0D").replace "\n" "%0A"

private def render : Name → String
  | .anonymous => ""
  | .num p n => (if p.isAnonymous then "" else render p ++ ".") ++ "#" ++ toString n
  | .str p s => (if p.isAnonymous then "" else render p ++ ".") ++ encode s

private def tag : ConstantInfo → String
  | .axiomInfo _ => "a"
  | .defnInfo _ => "d"
  | .thmInfo _ => "t"
  | .opaqueInfo _ => "o"
  | .quotInfo _ => "q"
  | .inductInfo _ => "i"
  | .ctorInfo _ => "c"
  | .recInfo _ => "r"


private def emit (kind : String) (refs : Array Name) : IO Unit := do
  for n in refs do
    IO.println s!"{kind}\t{render n}"

public def main : IO UInt32 := do
  initSearchPath (← findSysroot)
  let env ← importModules #[{module := `Init.Core}] {} (level := .private) (loadExts := false)
  for m in env.header.moduleNames, md in env.header.moduleData do
    for ci in md.constants do
      IO.println s!"@\t{render m}"
      IO.println "kind\tdeclaration"
      IO.println s!"{tag ci}\t{render ci.name}"
      unless ci matches .quotInfo _ do
        emit "type" ci.type.getUsedConstants
      match ci with
      | .defnInfo d => emit "value" d.value.getUsedConstants
      | .thmInfo t => emit "value" t.value.getUsedConstants
      | .opaqueInfo o => emit "value" o.value.getUsedConstants
      | .inductInfo i => emit "constructor" i.ctors.toArray
      | _ => pure ()
  return 0
