import Lean
open Lean

private def asciiIdent (s : String) : Bool :=
  match s.toList with
  | [] => false
  | c :: cs => (c.isAlpha || c == '_') && cs.all (fun d => d.isAlphanum || d == '_' || d == '\'')

unsafe def main : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let env ← importModules #[{module := `Init}] {} (loadExts := true)
  let words := (Parser.getTokenTable env).values.filter asciiIdent
  for s in words.qsort (· < ·) do IO.println s!"keyword {s}"
  let roots := env.constants.toList.filterMap fun (n, _) =>
    match n with
    | .str .anonymous s => if asciiIdent s then some s else none
    | _ => none
  for s in roots.mergeSort (· < ·) do IO.println s!"constant {s}"
