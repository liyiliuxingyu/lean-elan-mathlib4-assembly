#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# One module, three ordinals: the middle name is unqueryable and omitted.
set -eu
catalog=$1
archive=$2
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
"$catalog" build modern "$archive"
"$catalog" stats modern > stats
printf 'archives\t1\ndeclarations\t2\nunqueryable\t1\n' | cmp - stats
# 64-byte header + one 16-byte module record + 40 bytes per indexed name.
# Check the wire encoding independently, including the skipped name at ordinal 1.
test "$(od -An -tu1 -j152 -N1 modern | tr -d ' ')" = 18
patch_byte() { printf '%b' "$3" | dd of="$1" bs=1 seek="$2" conv=notrunc status=none; }
cp modern legacy
patch_byte legacy 7 '1'
patch_byte legacy 152 '\002'
names='cacheStageSix Other.cacheStageSix «Other».cacheStageSix cacheStageSix'
for mode in terms replay decide-prop lookup; do
    # The spelling variants deliberately share a canonical key.
    "$catalog" "$mode" modern $names > expected
    "$catalog" "$mode" legacy $names | cmp - expected
done
"$catalog" build legacy "$archive"
cmp legacy modern
# The other theorem has the same leaf under a different prefix. A forged
# ordinal must fail even when it points at an in-bounds theorem of the same kind.
for value in '\002' '\012' '\372'; do
    cp modern corrupt
    patch_byte corrupt 152 "$value"
    rc=0
    "$catalog" replay corrupt cacheStageSix Other.cacheStageSix > rows 2> err || rc=$?
    test "$rc" = 2
    printf 'verified-closed\tcacheStageSix\n' | cmp - rows
    test -s err
done
cp modern corrupt
patch_byte corrupt 7 '1'
rc=0
"$catalog" lookup corrupt Other.cacheStageSix >/dev/null 2>/dev/null || rc=$?
test "$rc" = 2
cp modern unknown
patch_byte unknown 7 '3'
rc=0
"$catalog" build unknown "$archive" 2>/dev/null || rc=$?
test "$rc" = 2
test "$(dd if=unknown bs=1 count=8 status=none)" = MLCAT003
printf '%s\n' 'catalog v1 upgrade, v2 ordinal gaps, full names, wrong kind and bounds passed'
