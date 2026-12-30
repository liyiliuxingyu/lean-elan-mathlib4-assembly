#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Kernel-XXXXXXXX)
echo "Results in $out"
uname -srm >"$out/Report.txt"
export LEAN_PATH=examples
nat=examples/Init/Data/Nat/Basic.olean
exe=./Linux/lean-v5-check

check_reports() {
    rc=0
    "$1" --explain examples/Init/Prelude.olean --all --lean-path >"$out/$2-prelude.tsv" 2>"$out/$2-prelude.err" || rc=$?
    test "$rc" = 1
    test ! -s "$out/$2-prelude.err"
    cmp "reports/$2-prelude.tsv" "$out/$2-prelude.tsv"
    rc=0
    "$1" --explain examples/Init/Data/Nat/Basic.olean --all --lean-path >"$out/$2-nat.tsv" 2>"$out/$2-nat.err" || rc=$?
    test "$rc" = 1
    test ! -s "$out/$2-nat.err"
    cmp "reports/$2-nat.tsv" "$out/$2-nat.tsv"
    rc=0
    "$1" --explain examples/History.olean --all --lean-path >"$out/$2-history.tsv" 2>"$out/$2-history.err" || rc=$?
    test "$rc" = "$3"
    test ! -s "$out/$2-history.err"
    cmp "reports/$2-history.tsv" "$out/$2-history.tsv"
    rc=0
    "$1" --explain examples/Collisions.olean --all --lean-path >"$out/$2-cases.tsv" 2>"$out/$2-cases.err" || rc=$?
    test "$rc" = 0
    test ! -s "$out/$2-cases.err"
    cmp "reports/$2-cases.tsv" "$out/$2-cases.tsv"
    echo "$2 reports matched" >>"$out/Report.txt"
}

echo 'Checking native x64 type inference on the same Lean 4.39 modules.'
check_reports ./Linux/previous prior 0
check_reports "$exe" current 0
for name in Nat.succ_le_succ Nat.le_trans Nat.le_antisymm Nat.lt_trans Nat.eq_of_beq_eq_true Nat.pow_pos Nat.sub_lt List.hasDecEq.go Char.ofNat._proof_1
do
    echo "Checking $name"
    "$exe" --explain examples/Init/Prelude.olean "$name" --lean-path
    echo "checked $name" >>"$out/Report.txt"
done
"$exe" --explain examples/History.olean History.eliminate --lean-path
for name in Nat.succ_add Nat.add_comm Nat.add_assoc Nat.sub_self Nat.zero_mul Nat.succ_lt_succ Nat.le_of_not_lt Nat.add_left_comm Nat.add_right_comm Nat.zero_sub Nat.succ_mul Nat.mul_comm Nat.beq.eq_def Nat.add_one_mul Nat.le_of_sub_le_sub_right
do
    echo "Checking $name"
    "$exe" --explain "$nat" "$name" --lean-path
    echo "checked $name" >>"$out/Report.txt"
done
rc=0
./Linux/previous --explain "$nat" Nat.succ_mul --lean-path >"$out/prior-limit.tsv" 2>"$out/prior-limit.err" || rc=$?
test "$rc" = 1
grep -F kernel-limit "$out/prior-limit.tsv" >/dev/null
rc=0
"$exe" --explain "$nat" Nat.sub_le_sub_iff_right --lean-path >"$out/limit.tsv" 2>"$out/limit.err" || rc=$?
test "$rc" = 1
grep -F kernel-limit "$out/limit.tsv" >/dev/null
rc=0
"$exe" --explain --library --lean-path <modules.nul >"$out/files.tsv" 2>"$out/files.err" || rc=$?
test "$rc" = 1
test ! -s "$out/files.err"
cmp reports/library.tsv "$out/files.tsv"
"$exe" --pack-library --lean-path <modules.nul >"$out/modules.bin"
unset LEAN_PATH
rc=0
"$exe" --explain --packed-library <"$out/modules.bin" >"$out/stream.tsv" 2>"$out/stream.err" || rc=$?
test "$rc" = 1
test ! -s "$out/stream.err"
cmp "$out/files.tsv" "$out/stream.tsv"
if "$exe" --explain --packed-library <modules.nul >"$out/bad.tsv" 2>"$out/bad.err"
then
    exit 1
fi
test ! -s "$out/bad.tsv"
echo 'PASS - Prelude 109 to 111 of 164. Nat.Basic 180 to 185 of 356. History 15 of 15. Collisions 201 of 201.' >>"$out/Report.txt"
echo 'PASS - restored import graph, identical file and stream reports, invalid input refused.' >>"$out/Report.txt"
cat "$out/Report.txt"
