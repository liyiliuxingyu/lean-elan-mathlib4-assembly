#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Compare two fresh imports of a closed set of three production cache modules.
set -euo pipefail
reader=$(realpath -- "$1")
corpus=$(realpath -- "$2")
leantar=$(realpath -- "$(command -v "$3")")
lean=$(realpath -- "$(command -v "$4")")
[[ $("$lean" --githash) == 6caaee842e9495688c1567e78c0e68dbb96942aa ]]
[[ $("$leantar" --version) == 'leantar 0.1.15' ]]
manifest=$(dirname -- "$0")/catalog-full-corpus.tsv
modules=(Mathlib.Tactic.DeclarationNames Mathlib.Tactic.Linter.Header Mathlib.Tactic.Linter.DirectoryDependency)
archives=()
for module in "${modules[@]}"; do
    row=$(awk -F '\t' -v name="$module" '$1 == name {print $2, $3}' "$manifest")
    read -r file digest <<< "$row"
    [[ -n $digest ]]
    (cd "$corpus" && printf '%s  %s\n' "$digest" "$file" | sha256sum --strict -c -)
    archives+=("$corpus/$file")
done

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
mkdir stock
"$leantar" --jobs 1 -f -C stock -x "${archives[@]}"
"$reader" --restore restored "${archives[@]}"
diff -qr stock restored
"$reader" --restore-olean modules "${archives[@]}"
(cd modules && find . -type f | sort) > modules.list
(cd stock && find . -type f -name '*.olean' | sort) > stock.list
cmp stock.list modules.list
while IFS= read -r path; do cmp "stock/$path" "modules/$path"; done < stock.list
cat > Consume.lean <<'LEAN'
import Mathlib.Tactic.DeclarationNames
#check Mathlib.Linter.getNamesFrom
#check Mathlib.Linter.firstNonImport?
example : (Lean.Name.anonymous.prefixes).contains Lean.Name.anonymous = true := by decide
LEAN
for tree in stock restored modules; do
    LEAN_PATH="$PWD/$tree/.lake/build/lib/lean" "$lean" -o "$tree.olean" Consume.lean > "$tree.out"
done
cmp stock.out restored.out
cmp stock.olean restored.olean
cmp stock.out modules.out
cmp stock.olean modules.olean
sha256sum restored.olean
