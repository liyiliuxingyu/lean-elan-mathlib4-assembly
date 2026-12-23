#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Run from a fresh scratch directory, once per trusted, staged SDK.
set -eu
prefix=$(cd "$1" && pwd)
inputs=$(cd "$2" && pwd)
tools=$prefix/bin
# leanexport and leanchecker also look up lean as a subprocess.
export PATH="$tools:$PATH"
unset LEAN_PATH LEAN_SRC_PATH LEAN_SYSROOT LEAN_CC ELAN_HOME
export LEAN_NUM_THREADS=1
"$tools/lake" --version >lake-version.txt
grep -F 'Lake version' lake-version.txt
"$tools/leanc" --print-cflags >cflags.txt
"$tools/leanc" --print-ldflags >ldflags.txt
cat cflags.txt ldflags.txt
cp "$inputs/Bootstrap.lean" "$inputs/Identity.lean" .
"$tools/lean" -j1 -o Identity.olean -c Identity.c Identity.lean
test -s Identity.c
LEAN_PATH=. "$tools/leanexport" Identity -- check_id >Identity.jsonl
"$tools/leanchecker" --from-export Identity.jsonl >identity-check.txt
grep -F 'accepts the solution' identity-check.txt
"$tools/leanexport" Init -- Nat.add_comm >addition.jsonl
"$tools/leanchecker" --from-export addition.jsonl >addition-check.txt
grep -F 'accepts the solution' addition-check.txt
echo '{"name":"Init.Data.UInt.Basic","isModule":true,"importArts":{},"plugins":[],"dynlibs":[],"options":{}}' >setup.json
LEAN_PATH=. "$tools/leanir" setup.json Test.ir Test.c
test -s Test.ir
grep -q Init_Data_UInt_Basic Test.c
sha256sum Identity.c Test.c
echo 'PASS: Lake, flag queries, exports, proof replay and IR'
"$tools/lean" -j1 -c Bootstrap.c Bootstrap.lean
test -s Bootstrap.c
"$tools/lean" -j1 --run Bootstrap.lean 100 >bootstrap.txt
test "$(cat bootstrap.txt)" = 142
sha256sum Bootstrap.c
echo 'PASS: import Lean, Std and Lake, emit C and run the program'
