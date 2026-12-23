#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Use a fresh scratch directory for each test.
set -eu
prefix=$(cd "$1" && pwd)
inputs=$(cd "$2" && pwd)
tools=$prefix/bin
export PATH="$tools:$PATH"
export LEAN_NUM_THREADS=1
unset LEAN_PATH LEAN_SRC_PATH LEAN_SYSROOT LEAN_CC LEAN_GITHASH ELAN_HOME
cp "$inputs/Probe.lean" "$inputs/Everything.lean" .
"$tools/leanexport" Mathlib.Data.Bool.Basic -- Bool.carry >bool.jsonl
test -s bool.jsonl
"$tools/leanchecker" --from-export bool.jsonl >bool-check.txt
grep -F 'accepts the solution' bool-check.txt
echo 'PASS: Mathlib.Data.Bool.Basic export and kernel replay'
# Inputs are decimal literals. Disable glob expansion when splitting the line.
set -f
set -- $(cat "$inputs/values.txt")
test "$#" = 264
"$tools/everything" "$@" >native.txt
cmp "$inputs/numeric.txt" native.txt
rc=0
"$tools/everything" 65 invalid >invalid.txt || rc=$?
test "$rc" = 2
sed -n '66p' "$inputs/numeric.txt" >one.txt
cmp invalid.txt one.txt
echo 'PASS: native Mathlib program on 264 inputs plus an invalid argument'
"$tools/lean" -j1 --run Probe.lean "$@" >program.txt
cmp native.txt program.txt
rc=0
"$tools/lean" -j1 --run Probe.lean 65 invalid >invalid-lean.txt || rc=$?
test "$rc" = 2
cmp invalid-lean.txt one.txt
echo 'PASS: interpreter agrees with native code and the numeric reference'
"$tools/lean" -j1 -c Everything.c Everything.lean
test -s Everything.c
cmp "$inputs/Everything.c" Everything.c
sha256sum Everything.c
echo 'PASS: import Mathlib and reproduce C from source'
