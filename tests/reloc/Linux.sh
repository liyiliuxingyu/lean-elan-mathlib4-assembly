#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Reloc-Linux-XXXXXX)
echo "Results in $out"
report="$out/Report.txt"
sha256sum -c Core.sha256 >"$out/Digests.log"
echo 'PASS - offline inputs.' >"$report"
check() {
    printf '%s  %s\n' "$1" "$2" | sha256sum -c -
}
mkdir "$out/Windows" "$out/Linux"
n=0
while read -r t k h
do
    Linux/lean-reloc build "Sources/$t/$k.s" "$out/$t/$k.o"
    check "$h" "$out/$t/$k.o"
    n=$((n+1))
done < Objects.txt
test "$n" = 11
tools="$out/Linux"
n=0
while read -r t app h a b c
do
    [ "$t" = Linux ] || continue
    set -- "$tools/$a.o"
    if [ -n "$b" ]; then set -- "$@" "$tools/$b.o"; fi
    if [ -n "$c" ]; then set -- "$@" "$tools/$c.o"; fi
    Linux/lean-link-elf --expect "$h" _start "$tools/$app" "$@"
    cmp "Linux/$app" "$tools/$app"
    n=$((n+1))
done < Programs.txt
test "$n" = 3
rel="$tools/lean-reloc"
while read -r t k h
do
    "$rel" dump "$out/$t/$k.o" "$out/$t/$k.s"
    cmp "Sources/$t/$k.s" "$out/$t/$k.s"
done < Objects.txt
echo 'PASS - 11 objects and three ELF tools.' >>"$report"
n=0
while read -r t a b basic table
do
    src="Demo/$t"
    d="$out/$t"
    "$rel" build "$src/Basic.s" "$d/Basic.o"
    check "$basic" "$d/Basic.o"
    "$tools/lean-slice" "$d/Basic.o" lp_mathlib_Bool_xor3 "$d/Xor.inc" "$a"
    "$tools/lean-slice" "$d/Basic.o" lp_mathlib_Bool_carry "$d/Carry.inc" "$b"
    cat "$src/Start.inc" "$d/Xor.inc" "$src/Gap.inc" "$d/Carry.inc" "$src/End.inc" >"$d/Functions.s"
    "$rel" build "$d/Functions.s" "$d/Functions.o"
    check "$table" "$d/Functions.o"
    n=$((n+1))
done < Modules.txt
test "$n" = 2
echo 'PASS - two complete Basic.o files and four original functions.' >>"$report"
n=0
ran=0
while read -r t which expected h program
do
    src="Demo/$t"
    d="$out/$t"
    dst="$d/$which"
    cat "$src/Header.inc" "$src/Call$which.inc" "$src/Middle.inc" "$src/Reloc$which.inc" "$src/Tail.inc" >"$dst.s"
    "$rel" build "$dst.s" "$dst.o"
    check "$h" "$dst.o"
    n=$((n+1))
    [ "$t" = Linux ] || continue
    "$tools/lean-link-elf" --expect "$program" _start "$dst" "$dst.o" "$d/Functions.o"
    if "$dst"; then exit 1; else test "$?" = "$expected"; fi
    echo "PASS $which $expected"
    ran=$((ran+1))
done < Masks.txt
test "$n-$ran" = 4-2
echo 'PASS - four callers, Linux sum 150 and carry 232, 16 results.' >>"$report"
src=Demo/Linux
d="$out/Linux"
bad="$out/Rejected.o"
reject() {
    if "$rel" "$@" >>"$out/Refusals.log" 2>&1; then exit 1; else test "$?" = 1; fi
    test ! -e "$bad"
}
cat "$src/Header.inc" "$src/CallSum.inc" "$src/Middle.inc" "$src/RelocCarry.inc" "$src/Tail.inc" >"$out/Mixed.s"
reject build "$out/Mixed.s" "$bad"
reject dump "$d/Sum.o" "$d/Carry.s"
reject build "$d/Carry.s" "$d/Sum.o"
reject check "$d/Sum.o" "$d/Carry.s"
reject build "$d/Xor.inc" "$bad"
"$rel" check "$d/Sum.o" "$d/Sum.s"
"$rel" check "$d/Carry.o" "$d/Carry.s"
echo 'PASS - five refusals, both callers preserved.' >>"$report"
cat "$report"
