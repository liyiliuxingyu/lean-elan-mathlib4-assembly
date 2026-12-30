#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Run from the project root after make -C linux all c-chars scalar-link scalar-images.
set -eu
if test "$#" -ne 3; then
    echo "Usage: sh tests/uint64/scalar/chars/linux.sh BUILD/lean4 INPUT.c NEW" >&2
    exit 2
fi
src=tests/uint64/scalar/chars
bin=$1
out=$3
mkdir "$out"
d=$out/work
mkdir "$d"
cp "$2" "$d/input.c"
cp "$bin/lean" "$bin/lean-c-chars" "$bin/lean-link-scalar" "$bin/lean-object-scalar" "$bin/lean-assemble-scalar" "$out/"
as --64 -o "$d/Raw.o" "$src/Entry.s"
for k in Link Entry
do
    case "$k" in
        Link) input=$bin/lean-link-scalar.o ;;
        Entry) input=$d/Raw.o ;;
    esac
    "$out/lean-object-scalar" --image "$input" "$out/$k.s"
    "$out/lean-assemble-scalar" "$out/$k.s" "$d/$k.o"
    cmp "$input" "$d/$k.o"
done
ld -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s -o "$d/Link" "$d/Link.o"
cmp "$out/lean-link-scalar" "$d/Link"

set --
for k in Space Printable Ascii Allowed
do
    case "$k" in
        Space) fn=lp_mathlib___private_Mathlib_Tactic_Linter_TextBased_UnicodeLinter_0__Mathlib_Linter_TextBased_UnicodeLinter_ASCII_allowedWhitespace ;;
        Printable) fn=lp_mathlib___private_Mathlib_Tactic_Linter_TextBased_UnicodeLinter_0__Mathlib_Linter_TextBased_UnicodeLinter_ASCII_printable ;;
        Ascii) fn=lp_mathlib___private_Mathlib_Tactic_Linter_TextBased_UnicodeLinter_0__Mathlib_Linter_TextBased_UnicodeLinter_ASCII_allowed ;;
        Allowed) fn=lp_mathlib_Mathlib_Linter_TextBased_UnicodeLinter_isAllowedCharacter ;;
    esac
    "$out/lean-c-chars" --asm "$fn" "$d/input.c" >"$out/$k.s"
    "$out/lean-c-chars" --object "$fn" "$d/input.c" "$d/$k.o"
    "$out/lean" --assemble-u64 "$out/$k.s" "$d/again-$k.o"
    cmp "$d/$k.o" "$d/again-$k.o"
    objcopy --redefine-sym "lean_u64_eval=$k"_lean_u64_eval "$d/$k.o" "$d/$k-gnu.o"
    set -- "$@" "$d/$k-gnu.o"
done
ld -m elf_x86_64 -s --build-id=none -z noexecstack -T "$src/../Scalar.ld" -o "$d/gnu" "$d/Entry.o" "$@"
"$d/Link" "$out/mathchars" "$d/Entry.o" Space "$d/Space.o" Printable "$d/Printable.o" Ascii "$d/Ascii.o" Allowed "$d/Allowed.o"
cmp "$out/mathchars" "$d/gnu"
"$d/Link" "$d/swapped" "$d/Entry.o" Space "$d/Space.o" Printable "$d/Allowed.o" Ascii "$d/Ascii.o" Allowed "$d/Printable.o"
"$out/mathchars" --all >"$d/actual.txt"
cmp "$d/actual.txt" "$src/Expected.txt"
python3 -B "$src/check_scanner.py" "$out/mathchars" --swapped "$d/swapped" --out "$d/Inputs"
echo 'PASS - MathChars, native Linux linker and GNU reference'
