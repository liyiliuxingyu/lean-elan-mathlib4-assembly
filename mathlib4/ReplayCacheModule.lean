-- SPDX-License-Identifier: Apache-2.0
import Lean.Replay

open Lean

namespace ReplayCacheModule

structure Counts where
  closed : Nat := 0
  relative : Nat := 0
  unverified : Nat := 0
  skipped : Nat := 0
  axioms : Nat := 0
  deriving Inhabited

/-- Consume one native replay row for the current original declaration slot. -/
def countTheorem (rows : Array String) (row ordinal : Nat) (counts : Counts) : IO Counts := do
  let some line := rows[row]? | throw (IO.userError s!"missing replay row for slot {ordinal}")
  let [status, index] := line.splitOn "\t" | throw (IO.userError s!"malformed replay row {row}")
  unless index == toString ordinal do
    throw (IO.userError s!"replay row {row}: expected slot {ordinal}, found {index}")
  match status with
  | "verified-closed" => return { counts with closed := counts.closed + 1 }
  | "verified-relative" => return { counts with relative := counts.relative + 1 }
  | "unverified" => return { counts with unverified := counts.unverified + 1 }
  | _ => throw (IO.userError s!"unknown replay classification {status}")

def check (moduleName : Name) (data : ModuleData) (rows : Array String)
    (base : Environment) : IO Unit := do
  if (base.getModuleIdx? moduleName).isSome then
    throw (IO.userError s!"target {moduleName} already present in its imports")
  unless data.constNames.size == data.constants.size do throw (IO.userError "name/count mismatch")
  let mut counts : Counts := {}
  let mut row := 0
  let mut records : Std.HashMap Name ConstantInfo := {}
  for ordinal in [:data.constants.size] do
    let ci := data.constants[ordinal]!
    unless data.constNames[ordinal]! == ci.name do
      throw (IO.userError s!"name mismatch at slot {ordinal}")
    if base.contains ci.name || records.contains ci.name then
      throw (IO.userError s!"pre-existing or duplicate name at slot {ordinal}: {ci.name}")
    records := records.insert ci.name ci
    if ci.isUnsafe || ci.isPartial then counts := { counts with skipped := counts.skipped + 1 }
    else if ci matches .axiomInfo _ then counts := { counts with axioms := counts.axioms + 1 }
    if ci matches .thmInfo _ then
      counts ← countTheorem rows row ordinal counts
      row := row + 1
  unless row == rows.size do throw (IO.userError "surplus native replay rows")
  let checked ← base.replay records
  for ci in data.constants do
    if ci.isUnsafe || ci.isPartial then continue
    let some got := checked.checked.get.find? ci.name
      | throw (IO.userError s!"declaration missing after replay: {ci.name}")
    if let .thmInfo raw := ci then
      let .thmInfo actual := got | throw (IO.userError s!"expected theorem: {ci.name}")
      unless raw == actual do throw (IO.userError s!"replayed theorem differs: {ci.name}")
  IO.println s!"{moduleName}\t{data.constants.size}\t{counts.skipped}\t{counts.axioms}\t{counts.closed}\t{counts.relative}\t{counts.unverified}"

end ReplayCacheModule

unsafe def main (args : List String) : IO Unit := do
  let [mod, olean, replayRows] := args
    | throw (IO.userError "usage: ReplayCacheModule.lean MODULE MODULE.olean REPLAY-ALL.tsv")
  unless Lean.githash == "6caaee842e9495688c1567e78c0e68dbb96942aa" do
    throw (IO.userError "expected Lean v4.19.0")
  initSearchPath (← findSysroot)
  let rows ← IO.FS.lines replayRows
  let (data, region) ← readModuleData olean
  try withImportModules data.imports {} (ReplayCacheModule.check mod.toName data rows) 0
  finally region.free
