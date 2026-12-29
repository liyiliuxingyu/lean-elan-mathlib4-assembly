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
    "$1" --explain "$nat" --all --lean-path >"$out/$2-nat.tsv" 2>"$out/$2-nat.err" || rc=$?
    test "$rc" = 1
    test ! -s "$out/$2-nat.err"
    cmp "reports/$2-nat.tsv" "$out/$2-nat.tsv"
    rc=0
    "$1" --explain examples/Collisions.olean --all --lean-path >"$out/$2-cases.tsv" 2>"$out/$2-cases.err" || rc=$?
    test "$rc" = "$3"
    test ! -s "$out/$2-cases.err"
    cmp "reports/$2-cases.tsv" "$out/$2-cases.tsv"
    echo "$2 reports matched" >>"$out/Report.txt"
}

echo 'Checking native x64 type inference on the same Lean 4.39 modules.'
check_reports ./Linux/previous prior 1
check_reports "$exe" current 0
for name in Nat.succ_add Nat.add_comm Nat.add_assoc Nat.sub_self Nat.zero_mul
do
    echo "Checking $name"
    "$exe" --explain "$nat" "$name" --lean-path
    echo "checked $name" >>"$out/Report.txt"
done
rc=0
"$exe" --explain "$nat" Nat.add_left_comm --lean-path >"$out/limit.tsv" 2>"$out/limit.err" || rc=$?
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
echo 'PASS - Init.Data.Nat.Basic 80 to 89 of 356. Collisions 161 to 201 of 201.' >>"$out/Report.txt"
echo 'PASS - restored import graph, identical file and stream reports, invalid input refused.' >>"$out/Report.txt"
cat "$out/Report.txt"
