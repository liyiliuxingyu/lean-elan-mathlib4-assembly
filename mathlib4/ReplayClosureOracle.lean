-- SPDX-License-Identifier: Apache-2.0
-- Independent ordinal/name enumeration over raw modules decoded by leantar.
import Lean

open Lean

namespace ReplayClosureOracle

/-- Submit the actual stored type and proof to a fresh extension of Init. -/
def checkInInit (env : Environment) (t : TheoremVal) : IO String := do
  let fresh := `ReplayClosureFresh
  if env.contains fresh || t.value.getUsedConstantsAsSet.contains t.name ||
      t.type.getUsedConstantsAsSet.contains t.name then
    throw (IO.userError s!"unexpected self-reference or name collision: {t.name}")
  let decl := Declaration.thmDecl { t with name := fresh, all := [fresh] }
  match env.addDeclCore 0 decl none true with
  | .ok _ => return "accepted"
  | .error (.unknownConstant ..) => return "deferred"
  | .error ex =>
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
    let status ← if targets.contains ordinal then checkInInit env t else pure "skipped"
    IO.println s!"{mod}\t{ordinal}\t{t.name.toStringWithSep "." true}\t{status}"

end ReplayClosureOracle

-- Each input row supplies a module, an independently extracted file and the
-- ordinals to recheck. Never retain an expression after freeing its region.
unsafe def main (args : List String) : IO Unit := do
  let [sysroot, batch] := args | throw (IO.userError "expected SYSROOT BATCH.tsv")
  unless Lean.githash == "6caaee842e9495688c1567e78c0e68dbb96942aa" do
    throw (IO.userError "expected Lean 4.19.0")
  searchPathRef.set [System.FilePath.mk sysroot / "lib" / "lean"]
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
