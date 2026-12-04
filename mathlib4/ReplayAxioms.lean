-- SPDX-License-Identifier: Apache-2.0
-- Optional upstream oracle for the axiom dependencies of accepted stored proofs.
import Lean.Util.CollectAxioms
import Lean

open Lean

abbrev Targets := Std.HashMap Name (Std.HashSet String)

def readTargets (path : System.FilePath) : IO Targets := do
  let mut targets : Targets := {}
  for line in ← IO.FS.lines path do
    let [mod, status, name] := line.splitOn "\t"
      | throw (IO.userError "expected module, classification, theorem TSV")
    if mod.isEmpty || name.isEmpty then throw (IO.userError "empty module or theorem name")
    match status with
    | "verified-relative" | "verified-closed" =>
      let moduleName := mod.toName
      targets := targets.insert moduleName ((targets[moduleName]?.getD {}).insert name)
    | "classical-tautology" | "unverified" | "not-established" => pure ()
    | _ => throw (IO.userError s!"unknown classification: {status}")
  return targets

unsafe def auditModule (env : @& Environment) (mod : Name) (wanted : Std.HashSet String)
    (state : CollectAxioms.State) : IO CollectAxioms.State := do
  unless (env.getModuleIdx? mod).isSome do throw (IO.userError s!"{mod} was not imported")
  let (data, region) ← readModuleData (← findOLean mod)
  try
    let mut found : Std.HashSet String := {}
    let mut names : Array Name := #[]
    for ci in data.constants do
      let .thmInfo raw := ci | continue
      let label := raw.name.toStringWithSep "." true
      unless wanted.contains label do continue
      if found.contains label then throw (IO.userError s!"{mod}: ambiguous theorem {label}")
      if raw.value.getUsedConstantsAsSet.contains raw.name ||
          raw.type.getUsedConstantsAsSet.contains raw.name then
        throw (IO.userError s!"{mod}: direct self-reference in {label}")
      let some (.thmInfo stored) := env.checked.get.find? raw.name
        | throw (IO.userError s!"{mod}: imported theorem {label} missing")
      unless stored.levelParams == raw.levelParams && stored.type == raw.type &&
          stored.value == raw.value do
        throw (IO.userError s!"{mod}: imported declaration differs for {label}")
      -- Keep only Names owned by the imported environment past region.free.
      names := names.push stored.name
      found := found.insert label
    for name in wanted do
      unless found.contains name do throw (IO.userError s!"{mod}: missing theorem {name}")
    return ((names.forM CollectAxioms.collect).run env).run state |>.2
  finally region.free

unsafe def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "usage: ReplayAxioms.lean RESULTS.tsv")
  unless Lean.githash == "6caaee842e9495688c1567e78c0e68dbb96942aa" do
    throw (IO.userError "expected the pinned Lean v4.19.0")
  let targets ← readTargets path
  initSearchPath (← findSysroot)
  let imports : Array Import := targets.toArray.map fun (mod, _) => {module := mod}
  withImportModules imports {} (fun env => do
    let mut count := 0
    let mut state : CollectAxioms.State := {}
    for (mod, names) in targets.toArray do
      state ← auditModule env mod names state
      count := count + names.size
    let out ← IO.getStdout
    out.putStrLn s!"selected-theorems\t{count}"
    let axioms := state.axioms.map (·.toStringWithSep "." true)
    for name in axioms.qsort (· < ·) do out.putStrLn s!"axiom\t{name}"
    out.flush
    IO.Process.exit 0) 0
