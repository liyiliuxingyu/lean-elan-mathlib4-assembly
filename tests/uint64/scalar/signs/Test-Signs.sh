#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Check-XXXXXXXX)
printf 'Results in %s\n' "$out"
cp Linux/lean Linux/lean-c-pair Linux/lean-link-scalar Linux/lean-assemble-scalar Linux/lean-object-scalar "$out/"
chmod +x "$out/"*
tool=$out/lean-c-pair
driver=$out/lean
lnk=$out/lean-link-scalar
for k in Entry Link
do
    "$out/lean-assemble-scalar" "Sources/Linux/$k.s" "$out/$k.o"
    "$out/lean-object-scalar" --image "$out/$k.o" "$out/$k.s"
    cmp "$out/$k.s" "Sources/Linux/$k.s"
done
echo 'PASS - entry and linker objects from canonical x86-64 assembly'
caller=Mathlib/Data/List/SignVariations.c
provider=Mathlib/Basic/Sign/Defs.c
compile() {
    dir=$out/$1
    mkdir "$dir"
    "$tool" --asm "$2" "$caller" "$provider" >"$dir/Code.s"
    cmp "$dir/Code.s" "Selected/Linux/$1.s"
    "$tool" --object "$2" "$caller" "$provider" "$dir/Direct.o"
    "$driver" --disassemble-u64-o "$dir/Direct.o" >"$dir/Recovered.s"
    cmp "$dir/Code.s" "$dir/Recovered.s"
    "$driver" --assemble-u64 "$dir/Recovered.s" "$dir/Rebuilt.o"
    cmp "$dir/Direct.o" "$dir/Rebuilt.o"
    "$tool" --program "$2" "$caller" "$provider" "$dir/Program"
    "$driver" --link-u64-o "$dir/Rebuilt.o" "$dir/Linked"
    cmp "$dir/Linked" "$dir/Program"
    printf 'PASS - %s assembly, object and executable\n' "$1"
}

set --
for name in Different Nonzero
do
    case "$name" in
        Different) fn=lp_mathlib_List_signVariations___redArg___lam__0 ;;
        Nonzero) fn=lp_mathlib_List_signVariations___redArg___lam__1 ;;
    esac
    compile "$name" "$fn"
    set -- "$@" "$name" "$out/$name/Rebuilt.o"
done
"$lnk" "$out/signs" "$out/Entry.o" "$@"
cmp "$out/signs" Linux/signs
"$out/signs"
"$out/signs" --all >"$out/Actual.txt"
cmp "$out/Actual.txt" Expected.txt
"$out/signs" --trace +0-++- >"$out/Trace.txt"
cmp "$out/Trace.txt" Trace.txt
cat "$out/Trace.txt"
test "$("$out/signs" 000)" = 0
test "$("$out/signs" '+-0+0-')" = 3
rc=0
"$out/signs" 1+ >"$out/Invalid.txt" 2>"$out/Usage.txt" || rc=$?
test "$rc" = 2 && test ! -s "$out/Invalid.txt" && test -s "$out/Usage.txt" || exit 1
"$lnk" "$out/Swapped" "$out/Entry.o" Different "$out/Nonzero/Direct.o" Nonzero "$out/Different/Direct.o"
rc=0
"$out/Swapped" --all >"$out/Wrong.txt" || rc=$?
test "$rc" = 3 && test ! -s "$out/Wrong.txt" || exit 1
echo 'PASS - 6561 results match Mathlib. Invalid input and swapped functions refused.' >"$out/Report.txt"
cat "$out/Report.txt"
