#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d)
printf 'Reports in %s\n' "$out"
export LEAN_PATH=examples
check() {
    printf 'Checking %s.%s\n' "$1" "$2"
    bin/lean-v5-check --explain "examples/$1.olean" "$1.$2" --lean-path
    status=0
    bin/lean-v5-check --explain "examples/$1.olean" --all --lean-path > "$out/$1.tsv" || status=$?
    test "$status" -eq 1
    cmp "reports/$1.tsv" "$out/$1.tsv"
    printf 'PASS - %s  %s checked  %s unsupported\n' "$1" "$3" "$4"
}
check SmallNat t 12 1
check Heterogeneous add 13 3
check DataFields cast 14 3
check Bounded value 22 6
check Indexed enter 11 5
check Rigid long 9 2
echo 'PASS - 6 named proofs and 101 verdicts, 81 checked, 20 unsupported, 0 rejected'
