#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Run from the project root after make -C linux all c-scalar scalar-link scalar-images.
set -eu
if test "$#" -ne 4; then
    echo "Usage: sh tests/uint64/scalar/linux.sh BUILD/lean4 input.c Module.o NEW" >&2
    exit 2
fi
src=tests/uint64/scalar
bin=$1
out=$4
mkdir "$out"
d=$out/work
mkdir "$d"
cp "$2" "$d/input.c"
cp "$3" "$d/Module.o"
cp "$bin/lean" "$bin/lean-c-scalar" "$bin/lean-link-scalar" "$bin/lean-object-scalar" "$bin/lean-assemble-scalar" "$out/"
as --64 -o "$d/Entry.o" "$src/Entry.s"
as --64 -o "$d/Reference.o" "$src/Reference.s"
for k in Link Table
do
    case "$k" in
        Link) input=$bin/lean-link-scalar.o ;;
        Table) input=$d/Entry.o ;;
    esac
    "$out/lean-object-scalar" --image "$input" "$out/$k.s"
    "$out/lean-assemble-scalar" "$out/$k.s" "$d/$k.o"
    cmp "$input" "$d/$k.o"
done
ld -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s -o "$d/Link" "$d/Link.o"
cmp "$out/lean-link-scalar" "$d/Link"

set --
for k in Upper Lower Alpha Digit Alphanum ToChar
do
    case "$k" in
        ToChar) fn=lp_mathlib_UInt8_toChar ;;
        *) fn=lp_mathlib_UInt8_isASCII$k ;;
    esac
    "$out/lean-c-scalar" --asm "$fn" "$d/input.c" >"$out/$k.s"
    "$out/lean-c-scalar" --object "$fn" "$d/input.c" "$d/$k.o"
    "$out/lean" --assemble-u64 "$out/$k.s" "$d/again-$k.o"
    cmp "$d/$k.o" "$d/again-$k.o"
    objcopy --redefine-sym "lean_u64_eval=$k"_lean_u64_eval "$d/$k.o" "$d/$k-gnu.o"
    set -- "$@" "$d/$k-gnu.o"
done
ld -m elf_x86_64 -s --build-id=none -z noexecstack -T "$src/Scalar.ld" -o "$d/gnu" "$d/Entry.o" "$@"
ld -m elf_x86_64 -s --gc-sections --build-id=none -z noexecstack -e _start -o "$d/reference" "$d/Entry.o" "$d/Reference.o" "$d/Module.o"
"$d/reference" >"$d/original.txt"
"$d/Link" "$out/byte-table" "$d/Table.o" Upper "$d/Upper.o" Lower "$d/Lower.o" Alpha "$d/Alpha.o" Digit "$d/Digit.o" Alphanum "$d/Alphanum.o" ToChar "$d/ToChar.o"
cmp "$out/byte-table" "$d/gnu"
"$out/byte-table" >"$d/actual.txt"
cmp "$d/original.txt" "$d/actual.txt"
python3 -B "$src/check_link.py" "$out/lean-link-scalar" "$d/Table.o" "$d" "$d/gnu" --out "$d/link-tests"
python3 -B "$src/check_scalar.py" "$out/lean-c-scalar" "$out/lean" --out "$d/scalar-tests"
echo 'PASS - original module vs. assembly on Linux, standalone linker and integer model'
