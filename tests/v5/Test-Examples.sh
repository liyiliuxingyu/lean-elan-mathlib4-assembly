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
    expected=1
    if [ "$4" -eq 0 ]; then expected=0; fi
    test "$status" -eq "$expected"
    cmp "reports/$1.tsv" "$out/$1.tsv"
    printf 'PASS - %s  %s checked  %s unsupported\n' "$1" "$3" "$4"
}
check SmallNat t 12 1
check Heterogeneous add 13 3
check DataFields cast 14 3
check Bounded value 22 6
check Indexed enter 11 5
check Rigid long 9 2
check Shared depth10 13 0
check Scoped four 10 1
echo 'PASS - 8 named proofs and 125 verdicts, 104 checked, 21 unsupported, 0 rejected'
