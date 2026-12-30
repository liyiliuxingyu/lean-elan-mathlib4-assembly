#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
if test "$#" != 1 || ! test -f "$1/Mathlib.olean"; then
    echo "Pass the matching lib/lean directory as argument 1." >&2
    exit 2
fi
lib=$(cd "$1" && pwd -P)
cd "$(dirname "$0")"
out=$(mktemp -d ./Graphs-XXXXXXXX)
printf 'Results in %s\n' "$out"
cp Linux/lean-edges Linux/lean-axioms "$out/"
chmod +x "$out/"*
n=0
while read -r label order graph masks imports
do
    echo "Reading $imports"
    # Only ASCII module identifiers from the bundled manifest.
    case "$imports" in ''|*[!a-zA-Z0-9_.' ']*) exit 2;; esac
    set -- $imports
    "$out/lean-edges" --modules "$lib" "$@" >"$out/$label.mods"
    echo "$order  $out/$label.mods" | sha256sum -c -
    "$out/lean-edges" --graph "$lib" "$@" >"$out/$label.bin"
    echo "$graph  $out/$label.bin" | sha256sum -c -
    "$out/lean-axioms" --digest "$out/$label.bin" >"$out/$label.txt"
    test "$(cat "$out/$label.txt")" = "$masks"
    echo "PASS - $label order, graph and axiom sets." >>"$out/Report.txt"
    n=$((n+1))
done <Expected/Groups.txt
test "$n" = 7
"$out/lean-axioms" --path 213440 Classical.choice "$out/Mathlib.bin" >"$out/Prime.tsv"
grep -Fq Nat.exists_infinite_primes "$out/Prime.tsv"
cat "$out/Prime.tsv"
echo "PASS - found a path from Nat.exists_infinite_primes to Classical.choice." >>"$out/Report.txt"
cat "$out/Report.txt"
