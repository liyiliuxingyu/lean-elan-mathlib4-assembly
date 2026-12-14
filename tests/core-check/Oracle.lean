-- SPDX-License-Identifier: Apache-2.0
import Lean

set_option autoImplicit false
open Lean

private def index (token : String) : Except String Nat := do
  let some n := (token.drop 1).toNat? | throw s!"bad index {token}"
  return n

private def pushTerm (stack : List Expr) (token : String) : Except String (List Expr) := do
  match token.front, stack with
  | 'S', rest => return mkSort (Lean.Level.ofNat (← index token)) :: rest
  | 'B', rest => return mkBVar (← index token) :: rest
  | 'A', f :: arg :: rest => return mkApp f arg :: rest
  | 'Z', t :: val :: body :: rest => return mkLet .anonymous t val body :: rest
  | 'M', t :: rest => return mkMData {} t :: rest
  | 'P', t :: body :: rest | 'L', t :: body :: rest =>
    let i ← index token
    let some bi := [BinderInfo.default, .implicit, .strictImplicit, .instImplicit][i]?
      | throw "bad binder info"
    let name := if i = 0 then Name.anonymous else Name.num .anonymous i
    let binder := if token.front == 'P' then mkForall else mkLambda
    return binder name bi t body :: rest
  | _, _ => throw s!"malformed expression at {token}"

private def parseTerm (source : String) : IO Expr := do
  match (source.splitOn " ").reverse.foldlM pushTerm [] with
  | .ok [e] => return e
  | _ => throw (IO.userError s!"malformed test term {source}")

-- Closedness is a precondition of the native kernel API.
private def infer? (env : Environment) (term : Expr) : Option Expr :=
  if term.hasLooseBVars then none else (Kernel.check env {} term).toOption

private def isType (env : Environment) (term : Expr) : Bool :=
  match infer? env term with
  | none => false
  | some t => match Kernel.whnf env {} t with
    | .ok wh => wh.isSort
    | .error _ => false

private def equivalent (env : Environment) (a b : Expr) : IO Bool := do
  match Kernel.isDefEq env {} a b with
  | .ok eq => return eq
  | .error _ => throw (IO.userError "kernel conversion failed")

private def compareRow (env : Environment) (row : String) (referenceOnly : Bool) : IO Bool := do
  let label :: inf :: chk :: term :: expected :: returned := row.splitOn "|"
    | throw (IO.userError "bad corpus row")
  let term ← parseTerm term
  let expected ← parseTerm expected
  let result := infer? env term
  let mut accepted := false
  if let some ty := result then
    if isType env expected then
      accepted ← equivalent env ty expected
  unless inf == toString result.isSome.toNat && chk == toString accepted.toNat do
    throw (IO.userError s!"{label}: kernel inferred {result.isSome}, accepted {accepted}")
  unless referenceOnly do
    match result, returned with
    | none, ["-"] => pure ()
    | some ty, [candidate] =>
      let candidate ← parseTerm candidate
      unless isType env candidate do
        throw (IO.userError s!"{label}: returned expression is not a type")
      unless ← equivalent env ty candidate do
        throw (IO.userError s!"{label}: inferred types differ")
    | _, _ => throw (IO.userError s!"{label}: unexpected inference result")
  return accepted

def main (args : List String) : IO Unit := do
  let file :: mode := args | throw (IO.userError "missing corpus")
  let referenceOnly := mode == ["reference-only"]
  unless referenceOnly || mode.isEmpty do throw (IO.userError "unexpected option")
  let env ← mkEmptyEnvironment
  let rows := (← IO.FS.lines file)
  if rows.isEmpty then throw (IO.userError "empty corpus")
  let mut successes := 0
  for row in rows do
    if ← compareRow env row referenceOnly then successes := successes + 1
  let kind := if referenceOnly then "reference only" else "assembly/kernel comparison"
  IO.println s!"Lean Kernel.check ({kind}): {successes} accepted, {rows.size - successes} rejected"
