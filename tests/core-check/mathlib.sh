#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Compare the standalone kernel on raw and archive-backed theorem inputs.
# leantar and the Lean-linked name enumerator only supply reference inputs.
set -eu
native=$1
reader=$2
leantar=$3
corpus=$4
test "$("$leantar" --version)" = 'leantar 0.1.15'
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
mkdir "$tmp/modules"
awk '$1 ~ /^Mathlib\.Logic\.(Basic|Equiv\.Defs|Function\.Basic|Lemmas|Nonempty|Unique)$/' \
  mathlib4/catalog-full-corpus.tsv > "$tmp/selected"
test "$(wc -l < "$tmp/selected")" = 6
: > "$tmp/accepted"
total=0
while read -r mod file digest; do
    archive=$corpus/$file
    printf '%s  %s\n' "$digest" "$archive" | sha256sum --check --strict --status
    "$leantar" --jobs 1 -f -C "$tmp/modules" -x "$archive"
    raw="$tmp/modules/.lake/build/lib/lean/$(printf %s "$mod" | tr . /).olean"
    "$reader" --canonical "$raw" > "$tmp/names"
    awk -F '\t' '$1=="theorem"{print $2}' "$tmp/names" > "$tmp/theorems"
    while IFS= read -r name; do
        a=0; b=0
        "$native" "$raw" "$name" > "$tmp/raw.out" 2> "$tmp/raw.err" || a=$?
        "$native" "$archive" "$name" > "$tmp/archive.out" 2> "$tmp/archive.err" || b=$?
        test ! -s "$tmp/raw.out" && test ! -s "$tmp/archive.out" || exit 1
        cmp "$tmp/raw.err" "$tmp/archive.err"
        test "$a" = "$b" || exit 1
        case "$a" in
            0) test ! -s "$tmp/raw.err"; printf '%s %s\n' "$mod" "$name" >> "$tmp/accepted" ;;
            1) grep -qx 'lean-cache-check: unsupported or malformed term' "$tmp/raw.err" ;;
            *) cat "$tmp/raw.err" >&2; exit 1 ;;
        esac
        total=$((total+1))
    done < "$tmp/theorems"
done < "$tmp/selected"
test "$total" = 817
LC_ALL=C sort "$tmp/accepted" > "$tmp/sorted"
printf '%s\n' 'Mathlib.Logic.Basic BAll.imp_left' 'Mathlib.Logic.Basic BAll.imp_right' \
    'Mathlib.Logic.Basic Fact.elim' 'Mathlib.Logic.Basic Fact.out' | cmp - "$tmp/sorted"
echo '6 Mathlib modules: 817 matching native cache verdicts, 4 proof checks passed, 813 unsupported'
python3 tests/core-check/dependencies.py mathlib "$tmp/modules"
