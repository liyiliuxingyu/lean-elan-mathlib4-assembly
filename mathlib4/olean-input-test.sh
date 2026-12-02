#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
reader=$1
module=$2
tmp=$3

stream() {
    "$reader" --stdin0 --lookup "$module"
}

set -- Nat.succ_injective 'Nat.«has.dot»' Nat.worker.017 absent Nat.worker.17 Nat.succ_injective
printf '%s\0' "$@" > "$tmp/names"
rc=0
"$reader" "$module" "$@" > "$tmp/expected" || rc=$?
test "$rc" -eq 1
rc=0
stream < "$tmp/names" > "$tmp/out" || rc=$?
test "$rc" -eq 1
cmp "$tmp/expected" "$tmp/out"
stream < /dev/null > "$tmp/out"
test ! -s "$tmp/out"

# Split a single record across reads and process a hit in the same stream.
head -c 150000 /dev/zero | tr '\0' 'a' > "$tmp/long"
{ cat "$tmp/long"; printf '\0Nat.worker.17\0'; } > "$tmp/names"
{ printf 'missing\t'; cat "$tmp/long"; printf '\ndefinition\tNat.worker.17\n'; } > "$tmp/expected"
rc=0
stream < "$tmp/names" > "$tmp/out" || rc=$?
test "$rc" -eq 1
cmp "$tmp/expected" "$tmp/out"

"$reader" "$module" Nat.succ_injective > "$tmp/expected"
for bad in '\0' 'x..y\0' 'unterminated'; do
    printf 'Nat.succ_injective\0%b' "$bad" > "$tmp/names"
    rc=0
    stream < "$tmp/names" > "$tmp/out" 2> "$tmp/error" || rc=$?
    test "$rc" -eq 2
    cmp "$tmp/expected" "$tmp/out"
    case "$bad" in
        unterminated) grep -Fq 'final NUL' "$tmp/error" ;;
        *) grep -Fq 'invalid qualified name' "$tmp/error" ;;
    esac
done

rc=0
stream < . > "$tmp/out" 2> "$tmp/error" || rc=$?
test "$rc" -eq 2
grep -Fq 'read standard input' "$tmp/error"
rc=0
printf 'Nat.worker.17\0' | stream > /dev/full 2> "$tmp/error" || rc=$?
test "$rc" -eq 2
grep -Fq 'failed to write' "$tmp/error"
bad_usage() {
    rc=0
    "$reader" --stdin0 "$@" > "$tmp/out" 2> "$tmp/error" || rc=$?
    test "$rc" -eq 2
    grep -Fq -- '--stdin0 --lookup' "$tmp/error"
}
bad_usage --lookup "$module" extra
bad_usage --term "$module"
bad_usage --lookup
