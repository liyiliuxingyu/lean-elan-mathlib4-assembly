#!/bin/sh
# Build a transient Lean source that fresh-checks cached theorems in Init alone.
# Usage: sh replay-kernel-oracle.sh /path/to/bin/lean /absolute/output-binary
set -eu
if test "$#" -ne 2; then
    printf '%s\n' 'usage: replay-kernel-oracle.sh LEAN OUTPUT_BINARY' >&2
    exit 2
fi
lean=$1
output=$2
test "$("$lean" --githash)" = 6caaee842e9495688c1567e78c0e68dbb96942aa || {
    printf '%s\n' 'Lean 4.19.0 Linux x86-64 required' >&2
    exit 2
}
prefix=$("$lean" --print-prefix)
case "$output" in
    /*) ;;
    *) output="$PWD/$output" ;;
esac
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT HUP INT TERM
cat > "$scratch/ReplayKernelOracle.lean" <<'LEAN'
import Lean
open Lean

def errorKind : Kernel.Exception → String
  | .unknownConstant _ n => s!"unknown-constant {n}"
  | .alreadyDeclared _ n => s!"already-declared {n}"
  | .declTypeMismatch .. => "declaration-type-mismatch"
  | .declHasMVars .. => "metavariables"
  | .declHasFVars .. => "free-variables"
  | .funExpected .. => "function-expected"
  | .typeExpected .. => "type-expected"
  | .letTypeMismatch .. => "let-type-mismatch"
  | .exprTypeMismatch .. => "expression-type-mismatch"
  | .appTypeMismatch .. => "application-type-mismatch"
  | .invalidProj .. => "invalid-projection"
  | .thmTypeIsNotProp .. => "theorem-type-not-proposition"
  | .other _ => "other-kernel-rejection"
  | .deterministicTimeout => "timeout"
  | .excessiveMemory => "memory-limit"
  | .deepRecursion => "recursion-limit"
  | .interrupted => "interrupted"

def checkFresh (env : Environment) (ordinal : Nat) (params : List Name)
    (type proof : Expr) : Except Kernel.Exception Unit := do
  let fresh := Name.mkNum `ReplayKernelFresh ordinal
  if env.contains fresh then
    throw <| .other "fresh declaration already exists"
  let decl := Declaration.thmDecl {
    name := fresh, levelParams := params, type := type, value := proof, all := [fresh]
  }
  -- Every call starts with the same Init-only environment. doCheck is explicit.
  let _ ← Environment.addDeclCore env 0 decl none true
  pure ()

def iffExample (goalReverse proofReverse badAssumption swapParams : Bool) : Expr × Expr :=
  let prop := mkSort levelZero
  let relation := mkApp2 (mkConst ``Iff) (mkBVar 1) (mkBVar 0)
  let domain := if goalReverse then mkBVar 1 else mkBVar 2
  let result := if goalReverse then mkBVar 3 else mkBVar 2
  let p := if swapParams then mkBVar 2 else mkBVar 3
  let q := if swapParams then mkBVar 3 else mkBVar 2
  let h := if badAssumption then mkBVar 0 else mkBVar 1
  let selector := mkConst (if proofReverse then ``Iff.mpr else ``Iff.mp)
  let proof := mkApp4 selector p q h (mkBVar 0)
  let type :=
    mkForall `P .default prop <|
    mkForall `Q .default prop <|
    mkForall `h .default relation <|
    mkForall `a .default domain result
  let value :=
    mkLambda `P .default prop <|
    mkLambda `Q .default prop <|
    mkLambda `h .default relation <|
    mkLambda `a .default domain proof
  (type, value)

def controls (env : Environment) : IO Bool := do
  let positive := checkFresh env 0 [] (mkConst ``True) (mkConst ``True.intro)
  if let .error e := positive then
    IO.eprintln s!"positive control rejected: {errorKind e}"
    return false
  IO.println "control-accepted\tTrue.intro"
  for (reverse, label) in [(false, "Iff.mp"), (true, "Iff.mpr")] do
    let (type, value) := iffExample reverse reverse false false
    match checkFresh env 20 [] type value with
    | .ok _ => IO.println s!"control-accepted\t{label}"
    | .error e =>
      IO.eprintln s!"positive {label} control rejected: {errorKind e}"
      return false
  let (mpType, wrongMp) := iffExample false true false false
  let (mprType, wrongMpr) := iffExample true false false false
  let (_, wrongMpAssumption) := iffExample false false true false
  let (_, wrongMprAssumption) := iffExample true true true false
  let (_, wrongMpOperands) := iffExample false false false true
  let (_, wrongMprOperands) := iffExample true true false true
  let negatives : Array (String × List Name × Expr × Expr) := #[
    ("False-from-True", [], mkConst ``False, mkConst ``True.intro),
    ("non-proposition", [], mkConst ``Nat, mkConst ``Nat.zero),
    ("loose-bound-variable", [], mkConst ``True, mkBVar 0),
    ("unknown-proof-constant", [], mkConst ``True, mkConst `ReplayMissingProof),
    ("Iff.mp-wrong-direction", [], mpType, wrongMp),
    ("Iff.mpr-wrong-direction", [], mprType, wrongMpr),
    ("Iff.mp-wrong-assumption", [], mpType, wrongMpAssumption),
    ("Iff.mpr-wrong-assumption", [], mprType, wrongMprAssumption),
    ("Iff.mp-swapped-propositions", [], mpType, wrongMpOperands),
    ("Iff.mpr-swapped-propositions", [], mprType, wrongMprOperands)
  ]
  let mut ok := true
  for h : i in [:negatives.size] do
    let (label, params, type, proof) := negatives[i]
    match checkFresh env (i + 1) params type proof with
    | .ok _ =>
      IO.println s!"control-unexpected-acceptance\t{label}"
      ok := false
    | .error e => IO.println s!"control-rejected\t{label}\t{errorKind e}"
  return ok

def main (args : List String) : IO UInt32 := do
  let sysroot :: raw :: targets := args | do
    IO.eprintln "usage: replay-kernel SYSROOT MODULE.olean [THEOREM ...]"
    return 2
  -- LEAN_PATH is intentionally ignored so this environment contains Init alone.
  searchPathRef.set [System.FilePath.mk sysroot / "lib" / "lean"]
  let env ← importModules #[{ module := `Init }] {} 0
  unless env.header.trustLevel == 0 do
    IO.eprintln "Init environment has nonzero trust level"
    return 2
  unless ← controls env do return 2
  let (data, _) ← readModuleData raw
  let selected := targets.toArray
  let mut failed := false
  let mut checked := 0
  for h : ordinal in [:data.constants.size] do
    let ci := data.constants[ordinal]
    if let .thmInfo value := ci then
      let text := value.name.toString
      let requested := selected.find? (fun wanted =>
          wanted == text || wanted.toName == value.name)
      if selected.isEmpty || requested.isSome then
        let label := requested.getD text
        checked := checked + 1
        match checkFresh env (ordinal + 100) value.levelParams value.type value.value with
        | .ok _ => IO.println s!"accepted\t{label}"
        | .error e =>
          IO.println s!"rejected\t{label}\t{errorKind e}"
          failed := true
  unless selected.isEmpty do
    for wanted in selected do
      unless data.constants.any (fun ci =>
          ci.isTheorem && (ci.name.toString == wanted || ci.name == wanted.toName)) do
        IO.println s!"missing\t{wanted}"
        failed := true
  IO.eprintln s!"fresh-kernel-checked {checked}"
  return if failed then 1 else 0
LEAN
(
    cd "$scratch"
    "$lean" --c=ReplayKernelOracle.c ReplayKernelOracle.lean
    "$prefix/bin/leanc" -O2 -o "$output" ReplayKernelOracle.c
)
