#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Verify new standalone proof values in Init against the exact cached types.
set -euo pipefail
export LC_ALL=C
bin=$(realpath -- "${1:?path to the built mathlib4 CLI directory}")
mode=${2:-fixture}
lean=$(command -v "${LEAN:-lean}")
lean=$(realpath -- "$lean")
[[ $("$lean" --githash) == 6caaee842e9495688c1567e78c0e68dbb96942aa ]]
export PATH="${lean%/*}:$PATH"
project=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
cat > Oracle.lean <<'LEAN'
import Lean
open Lean

-- Freshly check the exported value using the original cache type, independent
-- of the pretty-printed type and previous declarations in either module.
unsafe def check (env : Environment) (name : String) (source cert : ModuleData) : IO Unit := do
  let some (.thmInfo original) := source.constants.find? (fun c => c.name.toStringWithSep "." true == name)
    | throw (IO.userError s!"original theorem not found: {name}")
  let some (.thmInfo result) := cert.constants.find? (fun c => c.name == `cacheCertificate)
    | throw (IO.userError "missing generated theorem")
  let refs := result.value.getUsedConstantsAsSet
  if refs.contains `sorryAx || refs.contains original.name then throw (IO.userError s!"invalid reference: {name}")
  let fresh := `Stage12IndependentCertificate
  if env.contains fresh then throw (IO.userError "unexpected fresh-name collision")
  let decl := Declaration.thmDecl { original with name := fresh, all := [fresh], value := result.value }
  match env.addDeclCore 0 decl none true with
  | .ok _ => pure ()
  | .error ex => throw (IO.userError (← ex.toMessageData {} |>.toString))

unsafe def main (args : List String) : IO Unit := do
  let [list] := args | throw (IO.userError "expected a manifest")
  initSearchPath (← findSysroot)
  let env ← importModules #[{module := `Init}] {} 0
  let mut count := 0
  for row in ← IO.FS.lines list do
    let [name, path, exported] := row.splitOn "\t" | throw (IO.userError "invalid manifest")
    let (source, sr) ← readModuleData path
    try
      let (cert, cr) ← readModuleData exported
      try check env name source cert finally cr.free
    finally sr.free
    count := count + 1
  IO.println s!"{count} generated proof values accepted against the original theorem types in Init"
LEAN
index=0
certify() {
    local name=$1 raw=$2 archive=${3:-} catalog=${4:-}
    local output=Cert$index
    index=$((index+1))
    "$bin/mathlib-olean" --certify-prop "$raw" "$name" > "$output.lean"
    if [[ -n $archive ]]; then
        "$bin/mathlib-ltar" --certify-prop "$archive" "$name" | cmp - "$output.lean"
        "$bin/mathlib-catalog" certify-prop "$catalog" "$name" | cmp - "$output.lean"
    fi
    "$lean" -o "$output.olean" "$output.lean"
    printf '%s\t%s\t%s\n' "$name" "$raw" "$output.olean" >> checks
}

case $mode in
fixture)
    cat > Types.lean <<'LEAN'
import Init
namespace CertTest
theorem peirce {p q : Prop} : ((p → q) → p) → p :=
  fun h => Classical.byContradiction (fun hn => hn (h (fun hp => False.elim (hn hp))))
theorem alternatives (p q : Prop) : ¬(p ∨ q) ↔ ¬p ∧ ¬q :=
  ⟨fun h => ⟨fun a => h (.inl a), fun b => h (.inr b)⟩,
   fun h x => x.elim h.left h.right⟩
theorem higher : (∀ p : Prop, ¬p) → False := fun h => h True True.intro
theorem higherFalse : (∀ p : Prop, p) ↔ False := ⟨fun h => h False, False.elim⟩
theorem higherTrue : ∀ (p : Prop), (∀ _q : Prop, p) ↔ p :=
  fun _ => ⟨fun h => h False, fun h _ => h⟩
theorem noIff (p q : Prop) : (p ∧ ¬q) ∨ (¬p ∧ q) → ¬(p ↔ q) :=
  fun h e => h.elim (fun h => h.2 (e.mp h.1)) (fun h => h.1 (e.mpr h.2))
theorem four (a b c d : Prop) : (a ∨ b) ∧ (c ∨ d) → (b ∨ a) ∧ (d ∨ c) :=
  fun h => ⟨h.left.elim Or.inr Or.inl, h.right.elim Or.inr Or.inl⟩
theorem onlyTrue : True := True.intro
-- All twelve variables really occur. Enumerated branches exceed 1 MiB,
-- though pure Boolean evaluation still fits its own work budget.
theorem enormous (a b c d e f g h i j k l : Prop) :
    (a → a) ∧ (b → b) ∧ (c → c) ∧ (d → d) ∧ (e → e) ∧ (f → f) ∧
    (g → g) ∧ (h → h) ∧ (i → i) ∧ (j → j) ∧ (k → k) ∧ (l → l) :=
  ⟨id, id, id, id, id, id, id, id, id, id, id, id⟩
theorem vacuous (_a _b _c _d _e _f _g _h _i _j _k _l : Prop) : True := True.intro
end CertTest
LEAN
    "$lean" -o Types.olean Types.lean
    for name in peirce alternatives higher higherFalse higherTrue noIff four onlyTrue; do
        certify "CertTest.$name" Types.olean
    done
    certify CertTest.vacuous Types.olean
    [[ $(wc -c < Cert8.lean) -lt 4096 ]]
    if grep -q Classical.byCases Cert8.lean; then exit 1; fi
    "$bin/mathlib-olean" --decide-prop Types.olean CertTest.enormous > status
    printf 'classical-tautology\tCertTest.enormous\n' | cmp - status
    rc=0
    "$bin/mathlib-olean" --certify-prop Types.olean CertTest.enormous > rejected || rc=$?
    [[ $rc == 1 && ! -s rejected ]]
    printf 'CertTest.onlyTrue\tTypes.olean\tCert0.olean\n' > wrong
    if "$lean" --run Oracle.lean wrong > wrong-output 2>&1; then
        echo 'kernel accepted a certificate for the wrong statement' >&2
        exit 1
    fi
    grep -qi 'type mismatch' wrong-output
    ;;
corpus)
    rawroot=$(realpath -- "${MATHLIB_OLEAN_ROOT:?path containing Mathlib/}")
    archives=$(realpath -- "${FULL_CORPUS:?path to compressed archives}")
    catalog=$(realpath -- "${MATHLIB_INDEX:?catalog built from the pinned manifest}")
    declare -A bymodule
    while IFS=$'\t' read -r mod archive hash; do
        bymodule[$mod]=$archive
    done < "$project/catalog-full-corpus.tsv"
    while IFS=$'\t' read -r mod status name; do
        [[ $status == classical-tautology ]] || continue
        certify "$name" "$rawroot/${mod//.//}.olean" "$archives/${bymodule[$mod]}" "$catalog"
    done < "$project/proof-results.tsv"
    [[ $index == 59 ]]
    ;;
*) echo 'expected fixture or corpus' >&2; exit 2;;
esac
"$lean" --run Oracle.lean checks
