-- SPDX-License-Identifier: Apache-2.0
module
import all Lean.Util.CollectAxioms
import Lean.Util.Path
open Lean

-- The public inventory marks numeral components with a leading '#'.
private def render : Name → String
  | .anonymous => ""
  | .num p n => (if p.isAnonymous then "" else render p ++ ".") ++ "#" ++ toString n
  | .str p s => (if p.isAnonymous then "" else render p ++ ".") ++ s

private def field (s : String) : String :=
  ((s.replace "\t" "\\t").replace "\n" "\\n").replace "\r" "\\r"

private def text (names : Array Name) : String :=
  String.intercalate "," (names.toList.map (fun n => field (render n)))

-- Dependencies used by the official collector for each declaration kind.
private def refs (c : ConstantInfo) : Array Name := Id.run do
  let mut r := c.type.getUsedConstants
  match c with
  | .quotInfo _ => return #[]
  | .defnInfo v => r := r ++ v.value.getUsedConstants
  | .opaqueInfo v => r := r ++ v.value.getUsedConstants
  | .thmInfo v => r := r ++ v.value.getUsedConstants
  | .inductInfo v => r := r ++ v.ctors.toArray
  | _ => pure ()
  return r

private def tag : ConstantInfo → String
  | .axiomInfo _ => "a"
  | .defnInfo _ => "d"
  | .thmInfo _ => "t"
  | .opaqueInfo _ => "o"
  | .quotInfo _ => "q"
  | .inductInfo _ => "i"
  | .ctorInfo _ => "c"
  | .recInfo _ => "r"

private def indices (table : Std.HashMap Name Nat) (names : Array Name) : IO String := do
  let mut ids : Array String := #[]
  for n in names do
    let some k := table[n]? | throw <| IO.userError s!"missing constant {n}"
    ids := ids.push (toString k)
  return String.intercalate "," ids.toList

public def main (args : List String) : IO UInt32 := do
  if args.isEmpty then return 2
  initSearchPath (← findSysroot)
  let targets := args.toArray.map (fun s => ({module := s.toName} : Import))
  let env ← importModules targets {} (level := .private) (loadExts := false)
  let header := env.header
  if header.moduleNames.size != header.moduleData.size then throw <| IO.userError "incomplete module table"
  let mut names := #[]
  let mut table : Std.HashMap Name Nat := ∅
  let mut nthm := 0
  for md in header.moduleData do
    for ci in md.constants do
      if ci matches .thmInfo _ then nthm := nthm+1
      unless table.contains ci.name do
        table := table.insert ci.name names.size
        names := names.push ci.name
  IO.eprintln s!"Loaded {header.moduleNames.size} modules, {names.size} distinct constants, {nthm} theorem records"
  let collected := CollectAxioms.runM env do names.mapM CollectAxioms.collectAndGet
  IO.eprintln s!"Official dependency sets {collected.size}"
  let out ← IO.FS.Handle.mk "Vertices.tsv" .writeNew
  let rows ← IO.FS.Handle.mk "Statements.tsv" .writeNew
  let mut unresolved := 0
  let mut edges := 0
  for n in names, item in collected, k in [:names.size] do
    if !item.unresolved.isEmpty then
      unresolved := unresolved + 1
      if unresolved <= 3 then IO.eprintln s!"unresolved {n} {item.unresolved}"
    let some ci := env.checked.get.find? n | throw <| IO.userError s!"missing vertex {n}"
    let here := refs ci
    let ids ← indices table here
    let ax ← indices table item.axioms
    out.putStrLn s!"{k}\t{tag ci}\t{field (render n)}\t{ids}\t{ax}"
    edges := edges + here.size
    if k % 50000 == 0 then IO.eprintln s!"Vertices {k}"
  out.flush
  let mut same := 0
  let mut delta := 0
  for name in header.moduleNames, md in header.moduleData do
    let m := field (render name)
    for ci in md.constants do
      if let .thmInfo t := ci then
        let some i := table[t.name]? | throw <| IO.userError "missing theorem"
        let direct := refs ci
        let ids ← indices table direct
        let mut union : NameSet := {}
        for dep in direct do
          let some j := table[dep]? | throw <| IO.userError "unknown proof dependency"
          for ax in collected[j]!.axioms do union := union.insert ax
        let list := union.toArray.qsort Name.lt
        if list == collected[i]!.axioms then same := same+1 else delta := delta+1
        rows.putStrLn s!"{m}\t{i}\t{field (render t.name)}\t{ids}\t{text list}"
  rows.flush
  IO.println s!"Edges {edges}, unresolved {unresolved}, named matches {same}, per-record changes {delta}"
  return if unresolved == 0 && same+delta == nthm then 0 else 1
