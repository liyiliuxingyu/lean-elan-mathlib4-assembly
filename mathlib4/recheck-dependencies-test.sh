#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Usage: bash recheck-dependencies-test.sh MATHLIB_LTAR ARCHIVES LEAN
set -euo pipefail
if [[ $# != 3 ]]; then
    echo "usage: $0 MATHLIB_LTAR ARCHIVES LEAN" >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
reader=$(realpath "$1")
cache=$(realpath "$2")
lean=$(realpath "$3")
sysroot=$("$lean" --print-prefix)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir 'isolated scratch'
export TMPDIR="$work/isolated scratch"
driver=(python3 -B "$here/replay-closure-oracle.py" --lean "$lean" --archives "$cache"
        --ltar "$reader" --changes changes.tsv)
cat > changes.tsv <<'TSV'
Mathlib.Data.Multiset.Defs	new	verified-relative	Multiset.instPartialOrder._proof_12	deferred
Mathlib.Data.Finset.Defs	new	verified-relative	Finset.forall_coe	deferred
Mathlib.Data.Finset.Defs	new	verified-relative	Finset.partialOrder._proof_10	deferred
Mathlib.Data.Finset.Basic	new	verified-closed	Finset.filter_and._proof_10	accepted
TSV
awk -F '\t' '$5 == "deferred" {print $1 "\t" $4 "\taccepted"}' changes.tsv | LC_ALL=C sort > expected
"${driver[@]}" --batch-size 2 >actual
cmp expected actual
"${driver[@]}" >actual
cmp expected actual
expect_failure() {
    local message=$1
    shift
    if "$@" >actual 2>err; then
        echo "expected rejection for $message" >&2
        exit 1
    fi
    grep -F "$message" err >/dev/null || { cat err >&2; exit 1; }
    test ! -s actual
    test -z "$(ls -A "$TMPDIR")"
}
# Public CLI must not emit partial success if a later batch fails.
sed -i '1s/Multiset.instPartialOrder._proof_12/Finset.forall_coe/' changes.tsv
expect_failure 'missing theorem Finset.forall_coe' "${driver[@]}"
head -n1 changes.tsv > first
cat first >>changes.tsv
expect_failure 'repeated theorem' "${driver[@]}"
sed 's/verified-relative/verified-closed/' first >changes.tsv
expect_failure 'invalid change' "${driver[@]}"
sed 's/deferred/accepted/' first >changes.tsv
"${driver[@]}" >actual
test ! -s actual

# Exercise failure paths that no authentic, SHA-256-pinned archive can reach.
# Only this private fixture passes deliberately invalid values to saveModuleData.
cat > Fixture.lean <<'LEAN'
import Lean
open Lean

def thm (name : Name) (type proof : Expr) : ConstantInfo :=
  .thmInfo { name, type, value := proof, levelParams := [], all := [name] }

def main : IO Unit := do
  let t := mkConst ``True
  let intro := mkConst ``True.intro
  let constants := #[
    thm `badProof t (mkConst `badProof),
    thm `badType (mkConst `badType) intro,
    thm `badValue (mkConst ``False) intro,
    thm `badReference t (mkConst `NotImported)]
  saveModuleData "Fixture.olean" `Fixture {
    imports := #[{ module := `Init }], constants, constNames := constants.map ConstantInfo.name,
    entries := #[], extraConstNames := #[] }
LEAN
"$lean" --run Fixture.lean
for name in badProof badType badValue badReference; do
    printf 'Fixture\t%s\n' "$name" > request.tsv
    case "$name" in
        badProof|badType) message='self-reference' ;;
        *) message="kernel rejected $name" ;;
    esac
    expect_failure "$message" "$lean" --run "$here/ReplayClosureOracle.lean" -- "$sysroot" \
        request.tsv --recheck "$work"
done
echo "dependency rechecks passed"
