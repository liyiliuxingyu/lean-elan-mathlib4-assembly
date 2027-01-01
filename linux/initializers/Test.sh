#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
CDPATH=''
cd "$(dirname "$0")"
umask 077
case "$#" in
  0) manifest=RUNTIME.sha256 ;;
  1) [ "$1" = --verify ] || { echo "usage: sh Test.sh [--verify]" >&2; exit 2; }
     manifest=SHA256SUMS.txt ;;
  *) exit 2 ;;
esac
sha256sum -c "$manifest" > /dev/null
echo "PASS - $manifest"
out=$(mktemp -d)
clean() { rm -f "$out"/rows "$out"/error "$out"/mathlib "$out"/states; rmdir "$out"; }
trap clean EXIT
trap 'exit 1' HUP INT TERM
export LEAN_NUM_THREADS=2
unset LD_PRELOAD LD_LIBRARY_PATH
ulimit -s 102400
run() {
  if [ -n "${LEANASM_LIBDIR:-}" ]; then
    "$LEANASM_LIBDIR/ld-musl-x86_64.so.1" --library-path "$LEANASM_LIBDIR" "$@"
  else
    "$@"
  fi
}
run bin/Binomial > "$out/rows"
cmp "$out/rows" expected/Rows.txt
cat "$out/rows"
run bin/Binomial 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 > "$out/rows"
cmp "$out/rows" expected/All-rows.txt
run bin/Binomial 0 3 17 0 > "$out/rows"
cmp "$out/rows" expected/Repeated.txt
echo "PASS - rows 0..18, totals and repeated inputs"
for arg in abc 19; do
  status=0
  run bin/Binomial "$arg" > "$out/rows" 2> "$out/error" || status=$?
  test "$status" = 2
  test ! -s "$out/rows"
  if [ "$arg" = 19 ]; then
    cmp "$out/error" expected/Limit.txt
  else
    test ! -s "$out/error"
  fi
done
echo 'PASS - invalid arguments'
set --
n=0
while [ "$n" -lt 256 ]; do set -- "$@" "$n"; n=$((n+1)); done
run bin/Mathlib "$@" > "$out/mathlib"
cmp "$out/mathlib" expected/Bytes.txt
status=0
run bin/Mathlib 1 hi 2 > "$out/mathlib" || status=$?
test "$status" = 2
cmp "$out/mathlib" expected/Invalid.txt
echo 'PASS - Mathlib 0..255 and partial output'
run bin/Observe > "$out/states"
cmp "$out/states" expected/Guards.txt
echo 'PASS - 33402 guards, five snapshots, including repeated calls'
