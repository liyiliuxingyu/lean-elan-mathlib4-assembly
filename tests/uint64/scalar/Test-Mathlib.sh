#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Check-XXXXXXXX)
printf 'Results in %s\n' "$out"
cp Linux/* "$out/"
chmod +x "$out/"*
tool=$out/lean-c-scalar
driver=$out/lean
lnk=$out/lean-link-scalar
for k in Table Link
do
    "$out/lean-assemble-scalar" "Sources/Linux/$k.s" "$out/$k.o"
    "$out/lean-object-scalar" --image "$out/$k.o" "$out/$k.s"
    cmp "$out/$k.s" "Sources/Linux/$k.s"
done
echo 'PASS - entry and linker objects from canonical x86-64 assembly'
compile() {
    dir=$out/$1
    mkdir "$dir"
    "$tool" --asm "$2" input.c >"$dir/Code.s"
    cmp "$dir/Code.s" "Selected/Linux/$1.s"
    "$tool" --object "$2" input.c "$dir/Direct.o"
    "$driver" --disassemble-u64-o "$dir/Direct.o" >"$dir/Recovered.s"
    cmp "$dir/Code.s" "$dir/Recovered.s"
    "$driver" --assemble-u64 "$dir/Recovered.s" "$dir/Rebuilt.o"
    cmp "$dir/Direct.o" "$dir/Rebuilt.o"
    "$tool" --program "$2" input.c "$dir/Program"
    "$driver" --link-u64-o "$dir/Rebuilt.o" "$dir/Linked"
    cmp "$dir/Linked" "$dir/Program"
    printf 'PASS - %s assembly, object and executable\n' "$1"
}

set --
for name in Upper Lower Alpha Digit Alphanum ToChar
do
    case "$name" in
        ToChar) fn=lp_mathlib_UInt8_toChar ;;
        *) fn=lp_mathlib_UInt8_isASCII$name ;;
    esac
    compile "$name" "$fn"
    set -- "$@" "$name" "$out/$name/Rebuilt.o"
done
"$lnk" "$out/Byte-Table" "$out/Table.o" "$@"
cmp "$out/Byte-Table" Linux/byte-table
"$out/Byte-Table" >"$out/Actual.txt"
cmp "$out/Actual.txt" Expected.txt
test "$("$out/Byte-Table" 65)" = '65 1 0 1 0 1 65'
test "$("$out/Upper/Linked" 65)" = 1
test "$("$out/ToChar/Program" 255)" = 255
rc=0
"$out/Byte-Table" 256 >"$out/Invalid.txt" 2>"$out/Usage.txt" || rc=$?
test "$rc" = 2 && test ! -s "$out/Invalid.txt" && test -s "$out/Usage.txt" || exit 1
for sym in lp_mathlib_UInt8_toChar___boxed lp_mathlib_UInt8_noSuchFunction
do
    rc=0
    "$tool" --program "$sym" input.c "$out/Invalid" 2>"$out/$sym.txt" || rc=$?
    test "$rc" = 1 && test ! -e "$out/Invalid" && test -s "$out/$sym.txt" || exit 1
done
rc=0
"$lnk" "$out/Incomplete" "$out/Table.o" Upper "$out/Upper/Direct.o" 2>"$out/Missing.txt" || rc=$?
test "$rc" = 1 && test ! -e "$out/Incomplete" && test -s "$out/Missing.txt" || exit 1
printf '%s\n' 'PASS - GNU reference, 1536 results against Lean and four refusals' | tee "$out/Report.txt"
