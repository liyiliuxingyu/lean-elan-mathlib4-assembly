-- SPDX-License-Identifier: Apache-2.0
import Lean.Environment

open Lean

/-- Only open trusted matching .olean, .server and .private files. This
compares the kernel declaration arrays, not arbitrary extension data. -/
private def readParts (file : System.FilePath) : IO ModuleData := do
  let parts ← readModuleDataParts #[file, OLeanLevel.server.adjustFileName file,
    OLeanLevel.private.adjustFileName file]
  let some last := parts[2]? | throw <| IO.userError s!"missing private part for {file}"
  unless parts.size == 3 do throw <| IO.userError s!"incorrect part count for {file}"
  return last.1

private def sameValue (a b : ConstantInfo) : Bool :=
  match a.value? true, b.value? true with
  | some v, some w => v.equal w
  | none, none => true
  | _, _ => false

private def sameRules (a b : ConstantInfo) : Bool :=
  match a, b with
  | .recInfo v, .recInfo w =>
    v.rules.length == w.rules.length && (v.rules.zip w.rules).all fun (x, y) => x.rhs.equal y.rhs
  | _, _ => true

def main (args : List String) : IO UInt32 := do
  if args == ["--self-test"] then
    let x := mkLambda `x .default (mkSort .zero) (mkBVar 0)
    let y := mkLambda `y .default (mkSort .zero) (mkBVar 0)
    unless x == y && !(x.equal y) && x.equal x do
      throw <| IO.userError "binder name control failed"
    IO.println "strict expression comparison passed"
    return 0
  let [a, b] := args | throw <| IO.userError "provide two file paths"
  let left ← readParts a
  let right ← readParts b
  unless left.constants.size == right.constants.size do throw <| IO.userError "changed count"
  let mut n := 0
  let mut t := 0
  let mut v := 0
  let mut r := 0
  let mut th := 0
  for x in left.constants, y in right.constants do
    if x.name != y.name then throw <| IO.userError s!"order {x.name} {y.name}"
    if x.isTheorem then th := th + 1
    if x != y then
      n := n + 1
      if n < 6 then IO.println s!"different constant {x.name}"
    if !x.type.equal y.type then
      t := t + 1
      if t < 6 then IO.println s!"different type {x.name}"
    if !sameValue x y then
      v := v + 1
      if v < 6 then IO.println s!"different value {x.name}"
    if !sameRules x y then r := r + 1
  IO.println s!"{left.constants.size} constants {th} theorems {n} different {t} types {v} values {r} rules"
  return if n + t + v + r == 0 then 0 else 1
