-- SPDX-License-Identifier: Apache-2.0
-- Independent ordinal/name enumeration over raw modules decoded by leantar.
import Lean

open Lean

namespace ReplayClosureOracle

/-- Check each stored type and proof independently, discarding the extension. -/
def checkStored (env : Environment) (t : TheoremVal) (allowDeferred : Bool) : IO String := do
  let fresh := `ReplayClosureFresh
  if env.contains fresh || t.value.getUsedConstantsAsSet.contains t.name ||
      t.type.getUsedConstantsAsSet.contains t.name then
    throw (IO.userError s!"unexpected self-reference or name collision: {t.name}")
  let decl := Declaration.thmDecl { t with name := fresh, all := [fresh] }
  match env.addDeclCore 0 decl none true with
  | .ok _ => return "accepted"
  | .error ex =>
    if allowDeferred then
      if let .unknownConstant .. := ex then return "deferred"
    let detail ← ex.toMessageData {} |>.toString
    throw (IO.userError s!"kernel rejected {t.name}: {detail}")

def inspectModule (env : Environment) (mod : String) (data : ModuleData)
    (targets : Std.HashSet Nat) : IO Unit := do
  unless data.constNames.size == data.constants.size do throw (IO.userError "name/count mismatch")
  IO.println s!"{mod}\tmodule\t{data.constants.size}"
  for ordinal in [:data.constants.size] do
    let ci := data.constants[ordinal]!
    unless data.constNames[ordinal]! == ci.name do
      throw (IO.userError s!"{mod}: name mismatch at ordinal {ordinal}")
    let .thmInfo t := ci | continue
    let status ← if targets.contains ordinal then checkStored env t true else pure "skipped"
    IO.println s!"{mod}\t{ordinal}\t{t.name.toStringWithSep "." true}\t{status}"

-- Use the source module's own ModuleData. A lookup by name in the merged
-- environment could return another module's copy of a generated theorem.
def recheckModule (env : Environment) (mod : Name) (wanted : Std.HashSet String) : IO Unit := do
  let some idx := env.getModuleIdx? mod | throw (IO.userError s!"missing module {mod}")
  let data := env.header.moduleData[idx.toNat]!
  unless data.constNames.size == data.constants.size do throw (IO.userError s!"{mod}: name/count mismatch")
  let mut found : Std.HashSet String := {}
  for ci in data.constants, name in data.constNames do
    unless ci.name == name do throw (IO.userError s!"{mod}: declaration name mismatch")
    let .thmInfo t := ci | continue
    let key := t.name.toStringWithSep "." true
    unless wanted.contains key do continue
    if found.contains key then throw (IO.userError s!"{mod}: ambiguous theorem {key}")
    let verdict ← checkStored env t false
    IO.println s!"{mod}\t{key}\t{verdict}"
    found := found.insert key
  for key in wanted do
    unless found.contains key do throw (IO.userError s!"{mod}: missing theorem {key}")

unsafe def recheckBatch (batch : String) : IO Unit := do
  let mut roots : Array Import := #[]
  let mut requests : Std.HashMap Name (Std.HashSet String) := {}
  for line in ← IO.FS.lines batch do
    let [mod, key] := line.splitOn "\t" | throw (IO.userError "invalid recheck request")
    let name := mod.toName
    unless requests.contains name do roots := roots.push { module := name }
    let wanted := requests[name]?.getD {}
    if wanted.contains key then throw (IO.userError s!"{mod}: duplicate request for {key}")
    requests := requests.insert name (wanted.insert key)
  if roots.isEmpty then throw (IO.userError "empty recheck request")
  withImportModules roots {} (fun env => do
    unless env.header.trustLevel == 0 do throw (IO.userError "unexpected trust level")
    for root in roots do recheckModule env root.module requests[root.module]!) 0

end ReplayClosureOracle

-- Each input row supplies a module, an independently extracted file and the
-- ordinals to recheck. Never retain an expression after freeing its region.
unsafe def main (args : List String) : IO Unit := do
  let sysroot :: batch :: mode := args | throw (IO.userError "expected SYSROOT BATCH.tsv")
  unless Lean.githash == "6caaee842e9495688c1567e78c0e68dbb96942aa" do
    throw (IO.userError "expected Lean 4.19.0")
  let core := System.FilePath.mk sysroot / "lib" / "lean"
  if let "--recheck" :: paths := mode then
    if paths.isEmpty then throw (IO.userError "expected isolated module search paths")
    searchPathRef.set (core :: paths.map System.FilePath.mk)
    return ← ReplayClosureOracle.recheckBatch batch
  unless mode.isEmpty do throw (IO.userError "invalid oracle arguments")
  searchPathRef.set [core]
  let env ← importModules #[{ module := `Init }] {} 0
  unless env.header.trustLevel == 0 do throw (IO.userError "unexpected trust level")
  for line in ← IO.FS.lines batch do
    let mod :: path :: ordinals := line.splitOn "\t" | throw (IO.userError "invalid batch entry")
    let mut targets : Std.HashSet Nat := {}
    for text in ordinals do
      let some idx := text.toNat? | throw (IO.userError "non-numeric ordinal")
      targets := targets.insert idx
    let (data, region) ← readModuleData path
    try ReplayClosureOracle.inspectModule env mod data targets
    finally region.free
