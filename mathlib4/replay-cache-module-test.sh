#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
lean=$(command -v "${LEAN:-lean}")
lean=$(realpath -- "$lean")
export PATH="$(dirname -- "$lean"):$PATH"
reader=$(realpath -- "$1")
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
trap 'exit 1' HUP INT TERM
cd "$work"
cat > Source.lean <<'LEAN'
inductive Marker where
  | mark
def unitMarker := Marker.mark
theorem firstCheck : True := True.intro
theorem laterCheck : True := firstCheck
axiom externalWitness : True
unsafe def uncheckedMarker : Nat := 7
LEAN
"$lean" -o Source.olean Source.lean
run_status=0
"$reader" --replay-all Source.olean > rows || run_status=$?
test "$run_status" -le 1
check() { "$lean" --run "$here/ReplayCacheModule.lean" "$@"; }
check Source Source.olean rows > summary
# Inductives generate recursors and companion declarations in addition to the
# two named proofs. All native rows must be accounted for in the kernel report.
awk -F '\t' -v theorems="$(wc -l < rows)" 'NF!=7 || $1!="Source" || $2<=theorems ||
    $3<1 || $4!=1 || $5+$6+$7!=theorems {exit 1} END {if(NR!=1) exit 1}' summary

cat > Alter.lean <<'LEAN'
import Lean
open Lean
unsafe def main : IO Unit := do
  let (data, region) ← readModuleData "Source.olean"
  try
    for cycle in [false, true] do
      let constants := data.constants.map fun ci => Id.run do
        let .thmInfo th := ci | return ci
        if th.name == `firstCheck then
          return .thmInfo (if cycle then {th with value := mkConst `laterCheck}
                           else {th with type := mkConst `False, value := mkConst `True.intro})
        if cycle && th.name == `laterCheck then
          return .thmInfo {th with value := mkConst `firstCheck}
        return ci
      let file := if cycle then "Cycle.olean" else "Bad.olean"
      saveModuleData file `Source {data with constants}
  finally region.free
LEAN
"$lean" --run Alter.lean
reject() {
    pattern=$1
    shift
    if check "$@" > out 2> err; then echo "unexpected pass: $*" >&2; exit 1; fi
    test ! -s out
    grep -Fq "$pattern" err
}
reject "already present" Init Source.olean rows
reject "type mismatch" Source Bad.olean rows
reject "unknown constant" Source Cycle.olean rows
sed '1d' rows > missing
reject "expected slot" Source Source.olean missing
sed '$d' rows > short
reject "missing replay row" Source Source.olean short
cat rows rows > duplicate
reject "surplus" Source Source.olean duplicate
sed '1s/^[^[:space:]]*/invented/' rows > bad-status
reject "unknown replay classification" Source Source.olean bad-status
printf '%s\n' 'source-module replay accepted the controls and rejected seven invalid inputs'
