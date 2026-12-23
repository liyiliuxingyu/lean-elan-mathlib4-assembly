#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Use an isolated musl guest with the linked shell and trusted Init modules.
set -eu
prefix=$(cd "$1" && pwd)
inputs=$(cd "$2" && pwd)
lean=$prefix/bin/lean
work=$(mktemp -d)
trap 'rm -f "$work"/Platform.lean "$work"/Platform.olean "$work"/Platform.ilean "$work"/Platform.ir "$work"/Platform.ir.sig "$work"/Platform.c "$work"/Rejected.lean "$work"/bad.log "$work"/prefix.txt "$work"/program.txt "$work"/expected.txt "$work"/version.txt "$work"/usage.txt; rmdir "$work"' EXIT
unset LEAN_PATH LEAN_SRC_PATH LEAN_SYSROOT LEAN_CC LEAN_GITHASH ELAN_HOME
export LEAN_NUM_THREADS=1
cd "$work"
"$lean" --version > version.txt
cat version.txt
grep -F '4.39.0' version.txt
grep -F 'x86_64-unknown-linux-musl' version.txt
"$lean" --print-prefix > prefix.txt
test "$(cat prefix.txt)" = "$prefix"
test "$("$lean" --print-libdir)" = "$prefix/lib/lean"
"$lean" --help > usage.txt
grep -q 'run' usage.txt
cp "$inputs/Platform.lean" "$inputs/Rejected.lean" .
"$lean" -j1 -o Platform.olean -c Platform.c Platform.lean
test -s Platform.olean && test -s Platform.c || exit 1
if [ -f "$inputs/Platform.c" ]; then
    cmp Platform.c "$inputs/Platform.c"
    echo 'PASS: identical generated C'
fi
sha256sum Platform.c
"$lean" -j1 --run Platform.lean 100 > program.txt
printf 'x86_64-unknown-linux-musl\nfalse\ntrue\n142\n' > expected.txt
cat program.txt
cmp expected.txt program.txt
rc=0
"$lean" -j1 --run Platform.lean invalid || rc=$?
test "$rc" = 2
rc=0
"$lean" -j1 Rejected.lean > bad.log 2>&1 || rc=$?
test "$rc" = 1 && grep -qi 'type mismatch' bad.log || { cat bad.log; exit 1; }
echo 'PASS: Linux Lean version, paths, compiler, runtime and rejected proof'
