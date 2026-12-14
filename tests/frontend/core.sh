#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# A normal rejection must be status 1. Internal ownership errors use 3.
set -eu
native=$1
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' 0
trap 'exit 1' HUP INT TERM
casefile=$work/CoreExample.lean
run() {
    mode=$1
    shift
    status=0
    "$@" >"$work/out" 2>"$work/err" || status=$?
    if [ "$status" -ne "$expected" ]; then
        printf '%s expected status %s, got %s\n' "$mode" "$expected" "$status" >&2
        cat "$casefile" "$work/out" "$work/err" >&2
        exit 1
    fi
    if [ "$mode" != upstream ]; then
        test ! -s "$work/out"
        if [ "$status" -eq 0 ]; then
            test ! -s "$work/err"
        else
            grep -Eq '^lean-core-check:[0-9]+:[0-9]+: ' "$work/err"
        fi
    fi
}
compare() {
    run file "$native" "$casefile"
    run stdin "$native" - <"$casefile"
    if [ -n "$lean" ]; then
        run upstream "$lean" -j1 "$casefile"
    fi
}

lean=${2:-}
expected=0
cp "$here/core/accept.lean" "$casefile"
compare
expected=1
count=0
while IFS= read -r line; do
    printf '%s\n' "$line" >"$casefile"
    compare
    count=$((count + 1))
done <"$here/core/reject.txt"

# The transparent table deliberately excludes opaque declarations and
# tactics. Exercise these boundaries separately from the official oracle.
printf '%s\n' 'opaque nativeA : Type := Prop' 'example : Type := nativeA' >"$casefile"
run no-opaque "$native" "$casefile"
printf '%s\n' 'example : Type := by exact Prop' >"$casefile"
run no-tactics "$native" "$casefile"

# The values share a small graph, but expanding every reference would
# visit exponentially many nodes. Enforce the limit before checking it.
{
    echo 'def nativeTree0 : Type := Prop'
    i=0
    while [ "$i" -lt 40 ]; do
        printf 'def nativeTree%s : Type := nativeTree%s -> nativeTree%s\n' "$((i+1))" "$i" "$i"
        i=$((i+1))
    done
} >"$casefile"
run expansion-limit "$native" "$casefile"
grep -q 'resource limit exceeded' "$work/err"

# Each individual declaration is small enough. The first 125 additional
# uses fit the whole-file budget, and the next one exceeds it.
head -n 13 "$casefile" >"$work/prefix"
cp "$work/prefix" "$casefile"
i=0
while [ "$i" -lt 125 ]; do
    echo 'example : Type := nativeTree12' >>"$casefile"
    i=$((i+1))
done
expected=0
run expansion-within-file-budget "$native" "$casefile"
echo 'example : Type := nativeTree12' >>"$casefile"
expected=1
run total-expansion-limit "$native" "$casefile"
grep -q 'resource limit exceeded' "$work/err"
printf 'lean-core-check: accepted closed terms and transparent definitions, rejected %s invalid files, 2 unsupported inputs and 2 expansion overflows\n' "$count"
