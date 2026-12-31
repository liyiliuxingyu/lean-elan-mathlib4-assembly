#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Slice-Linux-XXXXXX)
echo "Results in $out"
report="$out/Report.txt"
sha256sum -c Core.sha256 >"$out/Digests.log"
echo 'PASS - verified offline inputs.' >"$report"
check() {
    printf '%s  %s\n' "$1" "$2" | sha256sum -c -
}
assemble() {
    Linux/lean-assemble-scalar "$1" "$2.o"
    check "$3" "$2.o"
}
mkdir "$out/Linux" "$out/Windows"
slice="$out/Linux/lean-slice"
while read -r target object program
do
    assemble "Sources/$target/slice.s" "$out/$target/slice" "$object"
    Linux/lean-object-scalar --image "$out/$target/slice.o" "$out/$target/slice.s"
    cmp "Sources/$target/slice.s" "$out/$target/slice.s"
    [ "$target" = Linux ] || continue
    Linux/lean-link-elf --expect "$program" _start "$slice" "$out/Linux/slice.o"
    cmp Linux/lean-slice "$slice"
done < Tools.txt
test -x "$slice" && test -s "$out/Windows/slice.o" || exit 1
echo 'PASS - rebuilt both slice.o files and the Linux lean-slice program.' >>"$report"
n=0
while read -r target key hash
do
    src="Objects/$target/$key"
    dest="$out/$target/$key"
    Linux/lean-object-scalar --image "$src/Direct.o" "$dest.s"
    cmp "$src/Recovered.s" "$dest.s"
    assemble "$dest.s" "$dest" "$hash"
    cmp "$src/Direct.o" "$dest.o"
    n=$((n+1))
done < Objects.txt
test "$n" = 18
echo 'PASS - 18 complete objects, byte for byte.' >>"$report"
n=0
runs=0
while read -r target level origin listing object program
do
    id="$target$level"
    dir="$out/$id"
    mkdir "$dir"
    "$slice" "$out/$target/Basic$level.o" lp_mathlib_Bool_xor3 "$dir/Body.inc" "$origin"
    check "$listing" "$dir/Body.inc"
    cat "Calls/$id/Start.inc" "$dir/Body.inc" "Calls/$id/End.inc" >"$dir/Call.s"
    assemble "$dir/Call.s" "$dir/Call" "$object"
    n=$((n+1))
    [ "$target" = Linux ] || continue
    Linux/lean-link-elf --expect "$program" _start "$dir/check" "$dir/Call.o"
    if "$dir/check"; then exit 1; else test "$?" = 150; fi
    echo "PASS $id 150"
    runs=$((runs+1))
done < Calls.txt
test "$n-$runs" = 10-5
echo 'PASS - 10 functions, 10 objects, 5 ELF programs, 40 Linux results, each mask 150.' >>"$report"
bad="$out/Rejected.inc"
reject() {
    if "$slice" "$@" >>"$out/Refusals.log" 2>&1; then exit 1; else test "$?" = 1; fi
    test ! -e "$bad"
}
obj="$out/Windows/Basic0.o"
reject "$obj" missing "$bad"
reject "$obj" lp_mathlib_Bool_xor3 "$bad" ffffffff
reject "$obj" initialize_mathlib_Mathlib_Data_Bool_Basic "$bad"
reject "$out/Linux/Basic0.o" initialize_mathlib_Mathlib_Data_Bool_Basic "$bad"
cp Calls.txt "$out/Taken.inc"
reject "$obj" lp_mathlib_Bool_xor3 "$out/Taken.inc"
cmp Calls.txt "$out/Taken.inc"
echo 'PASS - five refusals, no partial file, existing file preserved.' >>"$report"
cat "$report"
