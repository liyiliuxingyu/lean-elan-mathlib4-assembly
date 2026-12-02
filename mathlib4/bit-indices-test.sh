#!/bin/sh
# Exact arithmetic and CLI regression, independent of Lean and its cache.
set -eu
reader=$1
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT HUP INT TERM

check() {
    "$reader" bitindices "$1" > "$work/output"
    printf '%s\n' "$2" > "$work/expected"
    cmp "$work/expected" "$work/output"
}
check 0 '[]'
check 1 '[0]'
check 2 '[1]'
check 3 '[0, 1]'
check 37 '[0, 2, 5]'
check 255 '[0, 1, 2, 3, 4, 5, 6, 7]'
check 256 '[8]'
check 99999999 '[0, 1, 2, 3, 4, 5, 6, 7, 13, 14, 15, 16, 18, 20, 21, 22, 23, 24, 26]'
check 100000000 '[8, 13, 14, 15, 16, 18, 20, 21, 22, 23, 24, 26]'
check 100000001 '[0, 8, 13, 14, 15, 16, 18, 20, 21, 22, 23, 24, 26]'
check 2147483648 '[31]'
check 4294967296 '[32]'
check 4294967297 '[0, 32]'
check 9223372036854775808 '[63]'
check 18446744073709551616 '[64]'
check 18446744073709551619 '[0, 1, 64]'
check 1267650600246676145574707724289 '[0, 32, 64, 100]'
check 340282367000166625996085689103316680704 '[32, 64, 96, 128]'
check 57896044618658097711785492504343953927315557066662158946655541218828691177473 '[0, 33, 129, 255]'
all128=$(awk 'BEGIN {printf "[0"; for (i=1; i<128; ++i) printf ", %d",i; printf "]"}')
check 340282366920938463463374607431768211455 "$all128"
zeroes=$(awk 'BEGIN {for (i=0; i<20000; ++i) printf "0"}')
check "$zeroes" '[]'
check "${zeroes}4294967297" '[0, 32]'

reject() {
    status=0
    "$reader" "$@" > "$work/output" 2> "$work/error" || status=$?
    test "$status" -eq 2
    test ! -s "$work/output"
    test -s "$work/error"
}
reject bitindices
reject bitindices 1 2
reject bitindicesx 1
for bad in '' '-1' '+1' ' 1' '1 ' '0x10' '1.0' '1_0' '18446744073709551616x'; do
    reject bitindices "$bad"
done
status=0
"$reader" bitindices 37 > /dev/full 2> "$work/error" || status=$?
test "$status" -eq 2
test -s "$work/error"
printf '%s\n' 'Nat.bitIndices regression passed (22 exact outputs, 12 invalid invocations, output error)'
