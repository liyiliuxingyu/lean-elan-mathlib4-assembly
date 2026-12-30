#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Check-XXXXXXXX)
printf 'Results in %s\n' "$out"
cp Linux/lean Linux/lean-c-chars Linux/lean-link-scalar Linux/lean-assemble-scalar Linux/lean-object-scalar "$out/"
chmod +x "$out/"*
tool=$out/lean-c-chars
driver=$out/lean
lnk=$out/lean-link-scalar
for k in Entry Link
do
    "$out/lean-assemble-scalar" "Sources/Linux/$k.s" "$out/$k.o"
    "$out/lean-object-scalar" --image "$out/$k.o" "$out/$k.s"
    cmp "$out/$k.s" "Sources/Linux/$k.s"
done
echo 'PASS - entry and linker objects from canonical x86-64 assembly'
caller=Mathlib/Tactic/Linter/TextBased/UnicodeLinter.c
compile() {
    dir=$out/$1
    mkdir "$dir"
    "$tool" --asm "$2" "$caller" >"$dir/Code.s"
    cmp "$dir/Code.s" "Selected/Linux/$1.s"
    "$tool" --object "$2" "$caller" "$dir/Direct.o"
    cmp "$dir/Direct.o" "Selected/Linux/$1.o"
    "$driver" --disassemble-u64-o "$dir/Direct.o" >"$dir/Recovered.s"
    cmp "$dir/Code.s" "$dir/Recovered.s"
    "$driver" --assemble-u64 "$dir/Recovered.s" "$dir/Rebuilt.o"
    cmp "$dir/Direct.o" "$dir/Rebuilt.o"
    "$tool" --program "$2" "$caller" "$dir/Program"
    "$driver" --link-u64-o "$dir/Rebuilt.o" "$dir/Linked"
    cmp "$dir/Linked" "$dir/Program"
    printf 'PASS - %s assembly, object and program\n' "$1"
}
compile Space lp_mathlib___private_Mathlib_Tactic_Linter_TextBased_UnicodeLinter_0__Mathlib_Linter_TextBased_UnicodeLinter_ASCII_allowedWhitespace
compile Printable lp_mathlib___private_Mathlib_Tactic_Linter_TextBased_UnicodeLinter_0__Mathlib_Linter_TextBased_UnicodeLinter_ASCII_printable
compile Ascii lp_mathlib___private_Mathlib_Tactic_Linter_TextBased_UnicodeLinter_0__Mathlib_Linter_TextBased_UnicodeLinter_ASCII_allowed
compile Allowed lp_mathlib_Mathlib_Linter_TextBased_UnicodeLinter_isAllowedCharacter
"$lnk" "$out/mathchars" "$out/Entry.o" Space "$out/Space/Rebuilt.o" Printable "$out/Printable/Rebuilt.o" Ascii "$out/Ascii/Rebuilt.o" Allowed "$out/Allowed/Rebuilt.o"
cmp "$out/mathchars" Linux/mathchars
"$out/mathchars" --all >"$out/Actual.txt"
cmp "$out/Actual.txt" Expected.txt
rc=0
"$out/mathchars" --file Example.lean >"$out/Example.txt" || rc=$?
test "$rc" = 1
cmp "$out/Example.txt" Example.txt
cat "$out/Example.txt"
rc=0
"$out/mathchars" --file >"$out/Bad.txt" 2>"$out/Usage.txt" || rc=$?
test "$rc" = 2 && test ! -s "$out/Bad.txt" || exit 1
cp "$caller" "$out/Changed.c"
echo changed >>"$out/Changed.c"
rc=0
"$tool" --object lp_mathlib_Mathlib_Linter_TextBased_UnicodeLinter_isAllowedCharacter "$out/Changed.c" "$out/bad.o" 2>"$out/Rejected.txt" || rc=$?
test "$rc" = 1 && test ! -e "$out/bad.o" || exit 1
"$lnk" "$out/Swapped" "$out/Entry.o" Space "$out/Space/Direct.o" Printable "$out/Allowed/Direct.o" Ascii "$out/Ascii/Direct.o" Allowed "$out/Printable/Direct.o"
rc=0
"$out/Swapped" --all >"$out/Wrong.txt" 2>"$out/Mismatch.txt" || rc=$?
test "$rc" = 6 && test ! -s "$out/Wrong.txt" || exit 1
echo 'PASS - ELF, 1112064 scalars, file locations, three refusals.' >"$out/Report.txt"
cat "$out/Report.txt"
