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
  | prop | nat | boolean | integer
  | carrier (slot : Nat)
  | arrow (arg result : Simple)
  | listOf (element : Simple)
  | optionOf (element : Simple)
  deriving Inhabited, BEq
inductive Binding where
  | sort (u : Level)
  | term (type : Simple)
  | unused
abbrev Scope := List Binding

def supportedLevel (ps : List Name) : Level → Nat → Bool
  | _, 0 => false
  | .zero, _ => true
  | .param p, _ => ps.contains p
  | .succ l, d+1 => supportedLevel ps l d
  | _, _ => false

def simpleLevel (ctx : Scope) : Simple → Option Level
  | .prop | .nat | .boolean | .integer => some (.succ .zero)
  | .carrier slot => do
    let .sort u ← ctx[ctx.length-1-slot]? | none
    return u
  | .listOf a | .optionOf a => simpleLevel ctx a
  | .arrow .. => none

def arity : Simple → Nat
  | .arrow _ r => 1 + arity r
  | _ => 0

def simpleType (ctx : Scope) : Expr → Nat → Option Simple
  | _, 0 => none
  | .sort .zero, _ => some .prop
  | .const `Nat [], _ => some .nat
  | .const `Int [], _ => some .integer
  | .const `Bool [], _ => some .boolean
  | .bvar i, _ => do
    let .sort _ ← ctx[i]? | none
    return .carrier (ctx.length-1-i)
  | .forallE _ d b _, depth+1 => do
    let a ← simpleType ctx d depth
    let result ← simpleType (.unused :: ctx) b depth
    guard (arity a == 0 && arity result < 3)
    return .arrow a result
  | .app (.const n [u]) a, depth+1 => do
    let elem ← simpleType ctx a depth
    guard (simpleLevel ctx elem == some (.succ u))
    if n == `List then return .listOf elem
    if n == `Option then return .optionOf elem
    none
  | _, _ => none

def fixedType (n : Name) : Option Simple := do
  let arrow := Simple.arrow
  let binary (a r : Simple) := arrow a (arrow a r)
  if n == `Nat.zero then return .nat
  if n == `Nat.succ then return arrow .nat .nat
  if [`Bool.false, `Bool.true].contains n then return .boolean
  if [`Int.ofNat, `Int.negSucc].contains n then return arrow .nat .integer
  if n == `Bool.not then return arrow .boolean .boolean
  if n == `Int.neg then return arrow .integer .integer
  if n == `Not then return arrow .prop .prop
  if [`Nat.add, `Nat.mul, `Nat.sub, `Nat.div, `Nat.mod, `Nat.pow].contains n then return binary .nat .nat
  if [`Int.add, `Int.mul, `Int.sub].contains n then return binary .integer .integer
  if [`Bool.and, `Bool.or].contains n then return binary .boolean .boolean
  if [`Nat.le, `Nat.lt].contains n then return binary .nat .prop
  if [`Int.le, `Int.lt].contains n then return binary .integer .prop
  if n == `Nat.beq then return binary .nat .boolean
  none

mutual
  partial def termHasType (ps : List Name) (ctx : Scope) (e : Expr) (ty : Simple) (depth : Nat) : Bool :=
    if depth == 0 then false else match ty with
    | .prop => isProposition ps ctx e (depth-1)
    | _ => localType ps ctx e (depth-1) == some ty
  partial def localType (ps : List Name) (ctx : Scope) (e : Expr) (depth : Nat) : Option Simple := do
    if depth == 0 then none else
      match e with
      | .lit (.natVal n) => if n < 2^63 then return .nat else none
      | .const n [] => fixedType n
      | .bvar i =>
        let .term ty ← ctx[i]? | none
        return ty
      | .app (.app (.app (.const `OfNat.ofNat [.zero]) (.const `Nat [])) i)
          (.app (.const `instOfNatNat []) j) =>
        guard (i == j && termHasType ps ctx i .nat (depth-1))
        return .nat
      | .app (.const n [u]) a =>
        let elem ← simpleType ctx a (depth-1)
        if n == `id then
          guard (simpleLevel ctx elem == some u)
          return .arrow elem elem
        guard (simpleLevel ctx elem == some (.succ u))
        if n == `List.nil then return .listOf elem
        if n == `List.cons then return .arrow elem (.arrow (.listOf elem) (.listOf elem))
        if n == `List.length then return .arrow (.listOf elem) .nat
        if n == `Option.none then return .optionOf elem
        if n == `Option.some then return .arrow elem (.optionOf elem)
        none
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
        if recP d then return some .unused
        if let some ty := simpleType ctx d (depth-1) then return some (.term ty)
        if let .app (.const `Decidable []) p := d then
          if recP p then return some .unused
        if let .app (.const `DecidableEq [u]) a := d then
          if let some ty := simpleType ctx a (depth-1) then
            if simpleLevel ctx ty == some u then return some .unused
        return none
      if let some bnd := bind? then return isProposition ps (bnd :: ctx) b (depth-1)
      return false
    | .app (.const n [u]) a =>
      if n == `Nonempty || n == `Subsingleton then
        let some ty := simpleType ctx a (depth-1) | return false
        return simpleLevel ctx ty == some u
      return localType ps ctx e (depth-1) == some .prop
    | .app (.app (.const `Exists [u]) a) p =>
      let some ty := simpleType ctx a (depth-1) | return false
      if simpleLevel ctx ty != some u then return false
      if let .lam _ domain body _ := p then
        return simpleType ctx domain (depth-1) == some ty &&
          isProposition ps (.term ty :: ctx) body (depth-1)
      return localType ps ctx p (depth-1) == some (.arrow ty .prop)
    | .app (.app (.const n []) p) q =>
      if [`Or,`And,`Iff].contains n then return recP p && recP q
      return localType ps ctx e (depth-1) == some .prop
    | .app (.app (.app (.const n [u]) a) x) y =>
      if n != `Eq && n != `Ne then return localType ps ctx e (depth-1) == some .prop
      let some ty := simpleType ctx a (depth-1) | return false
      return simpleLevel ctx ty == some u && termHasType ps ctx x ty (depth-1) && termHasType ps ctx y ty (depth-1)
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
  let nat := mkConst `Nat
  let bool := mkConst `Bool
  let zero := mkNatLit 0
  let one := mkNatLit 1
  let u1 := Level.succ .zero
  let listNat := mkApp (mkConst `List [.zero]) nat
  let nilNat := mkApp (mkConst `List.nil [.zero]) nat
  let nilBool := mkApp (mkConst `List.nil [.zero]) bool
  let optionalZero := mkApp2 (mkConst `Option.some [.zero]) nat zero
  let eqAt := fun ty x y => mkApp3 (mkConst `Eq [u1]) ty x y
  let quantified := fun domain => mkForall .anonymous .default domain (mkConst `True)
  let num := fun index => mkApp3 (mkConst `OfNat.ofNat [.zero]) nat one (mkApp (mkConst `instOfNatNat) index)
  let predicate := fun name u ty => mkApp (mkConst name [u]) ty
  let existsAt := fun u ty p => mkApp (predicate `Exists u ty) p
  let natNe := fun x y => mkApp3 (mkConst `Ne [u1]) nat x y
  let natLambda := mkLambda `x .default nat (natNe (mkBVar 0) one)
  let positives := #[
    natNe zero one, predicate `Nonempty u1 nat, predicate `Subsingleton u1 nat,
    existsAt u1 nat natLambda, existsAt u1 nat (mkApp (mkConst `Nat.lt) zero),
    mkForall `p .default (mkForall .anonymous .default nat (mkSort .zero)) (existsAt u1 nat (mkBVar 0)),
    eqAt nat (num one) one,
    eqAt listNat (mkApp3 (mkConst `List.cons [.zero]) nat zero nilNat) nilNat,
    quantified (mkApp (mkConst `Decidable) (eqAt nat zero one)),
    quantified (mkApp (mkConst `DecidableEq [u1]) bool)]
  for e in positives do
    unless (kernelCheck env [] e).isOk do throw (IO.userError s!"positive data control rejected {e}")
  let negatives := #[
    natNe zero (mkConst `Bool.false), mkApp3 (mkConst `Ne [.zero]) nat zero zero,
    predicate `Nonempty .zero nat, mkApp (mkConst `Nonempty) nat,
    mkApp (mkConst `Nonempty [u1,u1]) nat, predicate `Nat.Nonempty u1 nat,
    predicate `Nonempty u1 zero, existsAt .zero nat natLambda,
    existsAt u1 nat (mkLambda `x .default bool (mkConst `True)),
    existsAt u1 nat (mkLambda `x .default nat (mkBVar 0)),
    existsAt u1 nat (mkLambda `x .default nat (mkBVar 1)),
    existsAt u1 nat (mkForall `x .default nat (mkConst `True)),
    mkForall `p .default (mkForall .anonymous .default bool (mkSort .zero)) (existsAt u1 nat (mkBVar 0)),
    mkSort .zero, mkBVar 0, mkConst `MissingStatementConstant, mkApp (mkConst `True) (mkConst `True),
    mkApp3 (mkConst `Eq [.zero]) (mkSort .zero) (mkConst `True) (mkConst `False),
    mkForall `A .default (mkSort (.param `undeclared)) (mkConst `True),
    eqAt nat (mkApp (mkConst `Nat.succ) (mkConst `Bool.true)) zero,
    mkApp3 (mkConst `Eq [.zero]) nat zero zero,
    eqAt (mkApp (mkConst `List [u1]) nat) nilNat nilNat,
    eqAt listNat nilNat nilBool,
    eqAt listNat (mkApp3 (mkConst `List.cons [.zero]) nat zero optionalZero) nilNat,
    eqAt nat (num zero) one,
    quantified (mkApp (mkConst `Decidable) zero),
    quantified (mkApp (mkConst `DecidableEq [.zero]) nat)]
  for e in negatives do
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
