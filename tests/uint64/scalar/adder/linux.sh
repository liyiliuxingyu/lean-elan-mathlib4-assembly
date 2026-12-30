#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Run from the project root after make -C linux all c-flow scalar-link scalar-images.
set -eu
if test "$#" -ne 4; then
    echo "Usage: sh tests/uint64/scalar/adder/linux.sh BUILD/lean4 input.c Module.o NEW" >&2
    exit 2
fi
src=tests/uint64/scalar/adder
bin=$1
out=$4
mkdir "$out"
d=$out/work
mkdir "$d"
cp "$2" "$d/input.c"
cp "$3" "$d/Module.o"
cp "$bin/lean" "$bin/lean-c-flow" "$bin/lean-link-scalar" "$bin/lean-object-scalar" "$bin/lean-assemble-scalar" "$out/"
as --64 -o "$d/Raw.o" "$src/Entry.s"
as --64 -o "$d/Reference.o" "$src/Reference.s"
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
for k in Sum Carry
do
    case "$k" in
        Sum) fn=lp_mathlib_Bool_xor3 ;;
        Carry) fn=lp_mathlib_Bool_carry ;;
    esac
    "$out/lean-c-flow" --asm "$fn" "$d/input.c" >"$out/$k.s"
    "$out/lean-c-flow" --object "$fn" "$d/input.c" "$d/$k.o"
    "$out/lean" --assemble-u64 "$out/$k.s" "$d/again-$k.o"
    cmp "$d/$k.o" "$d/again-$k.o"
    objcopy --redefine-sym "lean_u64_eval=$k"_lean_u64_eval "$d/$k.o" "$d/$k-gnu.o"
    set -- "$@" "$d/$k-gnu.o"
done
ld -m elf_x86_64 -s --build-id=none -z noexecstack -T "$src/../Scalar.ld" -o "$d/gnu" "$d/Entry.o" "$@"
ld -m elf_x86_64 -s --gc-sections --build-id=none -z noexecstack -e _start -o "$d/reference" "$d/Entry.o" "$d/Reference.o" "$d/Module.o"
"$d/reference" --all >"$d/original.txt"
"$d/Link" "$out/add8" "$d/Entry.o" Sum "$d/Sum.o" Carry "$d/Carry.o"
cmp "$out/add8" "$d/gnu"
"$out/add8" --all >"$d/actual.txt"
cmp "$d/original.txt" "$d/actual.txt"
"$d/Link" "$d/swapped" "$d/Entry.o" Sum "$d/Carry.o" Carry "$d/Sum.o"
rc=0
"$d/swapped" --all >"$d/wrong.txt" || rc=$?
test "$rc" = 3 && test ! -s "$d/wrong.txt" || exit 1
"$out/add8"
python3 -B "$src/../check_scalar.py" --flow "$out/lean-c-flow" "$out/lean" --out "$d/scalar-tests"
echo 'PASS - original module vs. assembly on Linux, standalone linker and integer model'
