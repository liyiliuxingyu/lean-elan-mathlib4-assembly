-- SPDX-License-Identifier: Apache-2.0
import Lean.Replay
import Lean.Util.Path
import Lean.Util.Sorry

open Lean

/-- Replay compares the signatures of duplicate theorems. Check each additional
body as well, using a fresh name and discarding the extended environment. -/
private def checkAgain (env : Kernel.Environment) (t : TheoremVal) : IO Unit := do
  let key := "_leanasm_replay_witness".toName
  if (env.find? key).isSome then throw <| IO.userError "witness name in use"
  let decl := Declaration.thmDecl { t with name := key, all := [key] }
  match env.addDeclCore 0 0 decl (cancelTk? := none) with
  | .ok _ => pure ()
  | .error ex =>
    let reason ← (ex.toMessageData {} |>.toString)
    throw <| IO.userError s!"duplicate proof {t.name}: {reason}"

/-- No cache is edited. Give the kernel a type-correct copy, then a value of
the wrong type. Ordinary replay must reject the first occurrence. Replaying
a matching duplicate alone skips its proof, so also exercise checkAgain. -/
private def controls (env : Kernel.Environment) : IO Unit := do
  let some (.thmInfo t) := env.find? "Eq.symm".toName
    | throw <| IO.userError "missing control"
  checkAgain env t
  let corrupt := { t with value := mkSort .zero }
  let probe := "_leanasm_replay_control".toName
  if (env.find? probe).isSome then throw <| IO.userError "control name in use"
  let fresh := ConstantInfo.thmInfo { corrupt with name := probe, all := [probe] }
  let rejected ← try
    let _ ← env.replay ((∅ : Std.HashMap Name ConstantInfo).insert probe fresh)
    pure false
  catch _ => pure true
  unless rejected do throw <| IO.userError "accepted a corrupt fresh proof"
  let _ ← env.replay ((∅ : Std.HashMap Name ConstantInfo).insert t.name (.thmInfo corrupt))
  let rejectedCopy ← try
    checkAgain env corrupt
    pure false
  catch _ => pure true
  unless rejectedCopy do throw <| IO.userError "accepted a corrupt duplicate proof"
  IO.eprintln "Controls passed: valid copy accepted, bad fresh and duplicate proofs rejected"


/-- The Win64 helper reports the smaller of free physical memory and commit
headroom. Yield before reading more files when another workload spikes. -/
@[extern "leanasm_free_mib"] opaque freeMiB : BaseIO UInt32

private def waitForMemory (limit : UInt32) : IO Unit := do
  if limit == 0 then return
  repeat
    let free ← freeMiB
    if free == 0xffffffff then throw <| IO.userError "GlobalMemoryStatusEx failed"
    if free >= limit then return
    IO.sleep 2000

private structure Progress where
  checked : Kernel.Environment
  done : NameSet := {}
  visiting : NameSet := {}
  count : Nat := 0
  deriving Nonempty

/-- Read the full private data for one module. The compacted regions remain
alive for the lifetime of this process because the kernel references them.
No .ir, compiler extensions or pre-populated kernel environment are loaded. -/
private def readPrivate (name : Name) : IO ModuleData := do
  let file ← findOLean name
  let server := OLeanLevel.server.adjustFileName file
  let priv := OLeanLevel.private.adjustFileName file
  let hasServer ← server.pathExists
  if hasServer != (← priv.pathExists) then
    throw <| IO.userError s!"incomplete part set: {name}"
  let files := if hasServer then #[file, server, priv] else #[file]
  let parts ← readModuleDataParts files
  let some first := parts[0]? | throw <| IO.userError s!"missing module: {name}"
  unless first.1.isModule == hasServer && parts.size == files.size do
    throw <| IO.userError s!"incorrect part set: {name}"
  let some last := parts.back? | throw <| IO.userError s!"missing module: {name}"
  return last.1

private partial def visit (out : IO.FS.Stream) (limit : UInt32)
    (s : Progress) (name : Name) : IO Progress := do
  if s.done.contains name then return s
  if s.visiting.contains name then throw <| IO.userError s!"cycle at {name}"
  waitForMemory limit
  let md ← readPrivate name
  let mut p := { s with visiting := s.visiting.insert name }
  for dep in md.imports do
    p ← visit out limit p dep.module
  waitForMemory limit
  let mut checked := p.checked
  let mut map : Std.HashMap Name ConstantInfo := ∅
  let mut skipped := 0
  let mut axioms := 0
  let mut thms := 0
  let mut holes := 0
  let mut extras : Array TheoremVal := #[]
  for ci in md.constants do
    if map.contains ci.name then throw <| IO.userError s!"duplicate within {name}: {ci.name}"
    map := map.insert ci.name ci
    if ci.isUnsafe || ci.isPartial then
      skipped := skipped + 1
    else
      match ci with
      | .thmInfo t =>
        thms := thms + 1
        if t.type.hasSorry || t.value.hasSorry then holes := holes + 1
        if (checked.find? ci.name).isSome then extras := extras.push t
      | .axiomInfo _ => axioms := axioms + 1
      | _ => pure ()
  try
    checked ← checked.replay map
    for t in extras do checkAgain checked t
  catch ex =>
    throw <| IO.userError s!"{name}: {ex}"
  out.putStrLn s!"{name.toString (escape := false)}\t{map.size}\t{skipped}\t{axioms}\t{thms}\t{extras.size}\t{holes}"
  out.flush
  return { checked, done := p.done.insert name, visiting := p.visiting.erase name, count := p.count + 1 }

/-- Only use trusted modules for the exact compiler version. -/
def main (args : List String) : IO UInt32 := do
  let testing := args == ["--self-test"]
  let roots := if testing then ["Init.Prelude"] else args
  if roots.isEmpty then
    IO.eprintln "usage: ReplayModules MODULE... | --self-test"
    return 2
  initSearchPath (← findSysroot)
  let raw := (← IO.getEnv "LEANASM_RESERVE_MIB").getD "0"
  let some limit := raw.toNat? | throw <| IO.userError "invalid LEANASM_RESERVE_MIB"
  if limit > 1048576 then throw <| IO.userError "reserve exceeds 1 TiB"
  let out ← IO.getStdout
  out.putStrLn "module\tconstants\tunsafe_or_partial\taxioms\ttheorems\tduplicates_rechecked\tdirect_sorry"
  out.flush
  let mut state : Progress := { checked := (← mkEmptyEnvironment).toKernelEnv }
  for name in roots do
    state ← visit out limit.toUInt32 state name.toName
  if testing then controls state.checked
  IO.eprintln s!"Accepted {state.count} modules"
  return 0
