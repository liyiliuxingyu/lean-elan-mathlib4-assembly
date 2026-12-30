#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
run() { ./lean-module "$1" Theorems.tsv "$2"; }
a=$(run --theorem Eq.symm)
b=$(run --theorem Nat.add_comm)
c=$(run --theorem Set.ext)
d=$(run --prefix Bool.bne)
printf '%s\n' "$a" | grep -F 'm000655'
printf '%s\n' "$b" | grep -Fx 'checked	Nat.add_comm'
printf '%s\n' "$c" | grep -F quotient
printf '%s\n' "$d" | grep -F Bool.bne_assoc
run --theorem Nat.le_trans | grep -Fx 'checked	Nat.le_trans'
run --theorem Nat.succ_lt_succ | grep -Fx 'checked	Nat.succ_lt_succ'
run --theorem Nat.pow_pos | grep -Fx 'checked	Nat.pow_pos'
run --theorem Nat.add_left_comm | grep -Fx 'checked	Nat.add_left_comm'
run --theorem Nat.succ_mul | grep -Fx 'checked	Nat.succ_mul'
run --theorem Nat.mul_comm | grep -Fx 'checked	Nat.mul_comm'
run --theorem Char.ofNat._proof_1 | grep -Fx 'checked	Char.ofNat._proof_1'
by_name=$(run --proofs Mathlib.Data.UInt)
by_id=$(run --proofs m007978)
test "$by_name" = "$by_id"
printf '%s\n' "$by_id" | grep -F Mathlib.Data.UInt
rc=0
run --theorem Eq.sym >/dev/null 2>&1 || rc=$?
test "$rc" -eq 2
rc=0
./lean-module --theorem Test-Lookup.sh Eq.symm >/dev/null 2>&1 || rc=$?
test "$rc" -eq 1
echo 'PASS - native lookup, diagnostics, prefix, module ID and negative controls.'
