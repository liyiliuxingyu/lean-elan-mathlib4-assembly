#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Compare a real selected closure against the pinned Lean compiler.
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
reader=$(realpath -- "$1")
corpus=$(realpath -- "$2")
lean=$(realpath -- "$(command -v "$3")")
core=$("$lean" --print-libdir)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
tool=(python3 "$here/cache-closure.py" --reader "$reader" --archives "$corpus" --lean "$lean")
module=Mathlib.Tactic.DeclarationNames
"${tool[@]}" list "$module" > modules.tsv
cut -f1 modules.tsv | LC_ALL=C sort > actual
printf '%s\n' "$module" Mathlib.Tactic.Linter.DirectoryDependency Mathlib.Tactic.Linter.Header | LC_ALL=C sort | cmp - actual
# Limit the restore's available inputs to these three archives. Exercise spaces
# in both input and output paths, a repeated root and a shared prerequisite.
mkdir "selected archives"
while IFS=$'\t' read -r _ archive _; do
    cp -- "$corpus/$archive" "selected archives/$archive"
done < modules.tsv
tool=(python3 "$here/cache-closure.py" --reader "$reader" --archives "selected archives" --lean "$lean")
"${tool[@]}" restore "lean library" "$module" Mathlib.Tactic.Linter.Header "$module"
"$reader" --restore-module "native library" "selected archives" "$core" "$module" Mathlib.Tactic.Linter.Header "$module"
diff -qr "lean library" "native library"
tree="$PWD/native library/.lake/build/lib/lean"
cat > Consume.lean <<'LEAN'
import Mathlib.Tactic.DeclarationNames
#check Mathlib.Linter.getNamesFrom
example : (Lean.Name.anonymous.prefixes).contains Lean.Name.anonymous = true := by decide
LEAN
LEAN_PATH="$tree" "$lean" -o Consume.olean Consume.lean
test -s Consume.olean
[[ $(find "lean library" -type f | wc -l) -eq 3 ]]
find "lean library" -type f -printf '%s\n' | awk '{n += $1} END {print n " module bytes"}'
# A changed selected archive must leave the requested destination unpublished.
printf X >> "selected archives/$(head -1 modules.tsv | cut -f2)"
if "${tool[@]}" restore "bad library" "$module" >out 2>err; then exit 1; fi
grep -q 'SHA-256 mismatch' err
test ! -e "bad library"
if "$reader" --restore-module "bad native" "selected archives" "$core" "$module" >out 2>err; then exit 1; fi
test -s err
test ! -e "bad native"
# A dependency-package root is stored under its own Lake package directory.
python3 "$here/cache-closure.py" --reader "$reader" --archives "$corpus" --lean "$lean" \
    restore "batteries library" Batteries.Data.List.Basic
"$reader" --restore-module "native batteries" "$corpus" "$core" Batteries.Data.List.Basic
diff -qr "batteries library" "native batteries"
pkg="$PWD/native batteries/.lake/packages/batteries/.lake/build/lib/lean"
[[ $(find "batteries library" -type f | wc -l) -eq 6 ]]
cat > ConsumeBatteries.lean <<'LEAN'
import Batteries.Data.List.Basic
example : ([1, 2, 3] : List Nat).length = 3 := rfl
LEAN
LEAN_PATH="$pkg" "$lean" -o ConsumeBatteries.olean ConsumeBatteries.lean
test -s ConsumeBatteries.olean
