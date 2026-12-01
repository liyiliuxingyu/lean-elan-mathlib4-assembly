#!/bin/sh
# Usage: sh statement11-kernel.sh /path/to/lean /path/containing/Mathlib.olean [manifest.tsv]
# The manifest's first tab-separated column is a module name. The default is
# the pinned 6,306-module catalog. Requires GNU as and the official Linux x86-64
# Lean 4.19.0 distribution, including leanc. Imports only the official Init.
set -eu
if [ "$#" -lt 2 ] || [ "$#" -gt 3 ]; then
    echo 'Usage: sh statement11-kernel.sh LEAN RAW_OLEAN_ROOT [MANIFEST.tsv]' >&2
    exit 2
fi
src=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
lean=$(realpath -- "$1")
root=$(realpath -- "$2")
manifest=$(realpath -- "${3:-$src/catalog-full-corpus.tsv}")
test "$("$lean" --githash)" = 6caaee842e9495688c1567e78c0e68dbb96942aa
prefix=$("$lean" --print-prefix)
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
trap 'exit 1' HUP INT TERM
cd "$scratch"
cat > StatementOracle.lean <<'LEAN'
import Lean
open Lean

inductive Simple where
  | prop
  | carrier (slot : Nat)
  | arrow (arg result : Simple)
  deriving Inhabited, BEq
inductive Binding where
  | sort (u : Level)
  | term (type : Simple)
  | proof
abbrev Scope := List Binding

def supportedLevel (ps : List Name) : Level → Nat → Bool
  | _, 0 => false
  | .zero, _ => true
  | .param p, _ => ps.contains p
  | .succ l, d+1 => supportedLevel ps l d
  | _, _ => false

def simpleType (ctx : Scope) : Expr → Nat → Option Simple
  | _, 0 => none
  | .sort .zero, _ => some .prop
  | .bvar i, _ => do
    let .sort _ ← ctx[i]? | none
    return .carrier (ctx.length-1-i)
  | .forallE _ d b _, depth+1 => do
    let a ← simpleType ctx d depth
    if let .arrow .. := a then none else
      return .arrow a (← simpleType (.proof :: ctx) b depth)
  | _, _ => none

mutual
  partial def termHasType (ps : List Name) (ctx : Scope) (e : Expr) (ty : Simple) (depth : Nat) : Bool :=
    if depth == 0 then false else match ty with
    | .prop => isProposition ps ctx e (depth-1)
    | _ => localType ps ctx e (depth-1) == some ty
  partial def localType (ps : List Name) (ctx : Scope) (e : Expr) (depth : Nat) : Option Simple := do
    if depth == 0 then none else
      match e with
      | .bvar i =>
        let .term ty ← ctx[i]? | none
        return ty
      | .app f a =>
        let .arrow arg result ← localType ps ctx f (depth-1) | none
        guard (termHasType ps ctx a arg (depth-1))
        return result
      | _ => none
  partial def isProposition (ps : List Name) (ctx : Scope) (e : Expr) (depth : Nat) : Bool := Id.run do
    if depth == 0 then return false
    let recP := fun t => isProposition ps ctx t (depth-1)
    match e with
    | .const n [] => return n == `True || n == `False
    | .forallE _ d b _ =>
      let bind? : Option Binding := Id.run do
        if let .sort .zero := d then return some (.term .prop)
        if let .sort u := d then return if supportedLevel ps u 32 then some (.sort u) else none
        if recP d then return some .proof
        if let some ty := simpleType ctx d 4 then return some (.term ty)
        return none
      if let some bnd := bind? then return isProposition ps (bnd :: ctx) b (depth-1)
      return false
    | .app (.app (.const n []) p) q => return [`Or,`And,`Iff].contains n && recP p && recP q
    | .app (.app (.app (.const `Eq [u]) a) x) y =>
      let some ty := simpleType ctx a 4 | return false
      let expected := match ty with
        | .prop => some (.succ .zero)
        | .carrier slot => do
          let .sort v ← ctx[ctx.length-1-slot]? | none
          return v
        | _ => none
      return expected == some u && termHasType ps ctx x ty (depth-1) && termHasType ps ctx y ty (depth-1)
    | _ => return localType ps ctx e (depth-1) == some .prop
end


@[extern "statement11_check"]
opaque classifyStored (raw : @& ByteArray) (ordinal : USize) : UInt8

-- Giving a fresh definition type Prop and the candidate statement as its
-- value makes the official kernel check the statement itself has type Prop.
def kernelCheck (env : Environment) (params : List Name) (e : Expr) : Except Kernel.Exception Unit := do
  let fresh := `StatementOracleFresh
  let decl := Declaration.defnDecl {
    name := fresh, levelParams := params, type := mkSort .zero, value := e,
    hints := .abbrev, safety := .safe, all := [fresh]
  }
  let _ ← env.addDeclCore 0 decl none true
  return ()

def checkData (env : Environment) (d : ModuleData) (raw : ByteArray) (mod : String) : IO (Nat × Nat) := do
  let mut total := 0
  let mut accepted := 0
  for h : i in [:d.constants.size] do
    let .thmInfo t := d.constants[i] | continue
    total := total + 1
    let expected := isProposition t.levelParams [] t.type 256
    let actual := classifyStored raw i.toUSize
    if actual != (if expected then 1 else 0) then
      throw (IO.userError s!"{mod}: {t.name}: assembly {actual}, AST reference {expected}")
    if expected then
      match kernelCheck env t.levelParams t.type with
      | .ok _ => accepted := accepted+1
      | .error ex =>
        let message ← ex.toMessageData {} |>.toString
        throw (IO.userError s!"{mod}: {t.name}: {message}")
  return (total, accepted)

unsafe def checkFile (env : Environment) (file : System.FilePath) (mod : String) : IO (Nat × Nat) := do
  let raw ← IO.FS.readBinFile file
  let (d,r) ← readModuleData file
  try checkData env d raw mod finally r.free

unsafe def main (args : List String) : IO Unit := do
  let [sysroot, root, manifest] := args | throw (IO.userError "expected sysroot, raw root, manifest")
  searchPathRef.set [System.FilePath.mk sysroot / "lib" / "lean"]
  let env ← importModules #[{module := `Init}] {} 0
  if env.contains `StatementOracleFresh then throw (IO.userError "fresh name already present")
  let propEq := mkApp3 (mkConst `Eq [.succ .zero]) (mkSort .zero) (mkConst `True) (mkConst `False)
  unless (kernelCheck env [] propEq).isOk do throw (IO.userError "positive kernel control failed")
  for e in #[mkSort .zero, mkBVar 0, mkConst `MissingStatementConstant, mkApp (mkConst `True) (mkConst `True),
      mkApp3 (mkConst `Eq [.zero]) (mkSort .zero) (mkConst `True) (mkConst `False),
      mkForall `A .default (mkSort (.param `undeclared)) (mkConst `True)] do
    if (kernelCheck env [] e).isOk then throw (IO.userError s!"negative kernel control accepted {e}")
  let mut total := 0
  let mut accepted := 0
  let mut modules := 0
  for row in ← IO.FS.lines manifest do
    let mod := (row.splitOn "\t").head!
    let file := System.FilePath.mk root / (mod.replace "." "/" ++ ".olean")
    let (count, positives) ← checkFile env file mod
    total := total + count
    accepted := accepted + positives
    modules := modules + 1
  IO.println s!"{modules} modules, {total} theorem statements matched, {accepted} propositions checked in Init"
LEAN
for unit in statement11-oracle-ffi replay_statement olean_read olean_index olean_term_data; do
    as --64 -I "$src" -o "$unit.o" "$src/$unit.s"
done
"$lean" -c StatementOracle.c StatementOracle.lean
"$prefix/bin/leanc" -O2 -o oracle StatementOracle.c ./*.o
./oracle "$prefix" "$root" "$manifest"
