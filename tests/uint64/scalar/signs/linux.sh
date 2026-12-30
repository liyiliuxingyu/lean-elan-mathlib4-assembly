#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Run from the project root after make -C linux all c-pair scalar-link scalar-images.
set -eu
if test "$#" -ne 5; then
    echo "Usage: sh tests/uint64/scalar/signs/linux.sh BUILD/lean4 PairsRoot Caller.o Provider.o NEW" >&2
    exit 2
fi
src=tests/uint64/scalar/signs
bin=$1
out=$5
mkdir "$out"
d=$out/work
mkdir "$d"
cp "$2/Mathlib/Data/List/SignVariations.c" "$d/input.c"
cp "$2/Mathlib/Basic/Sign/Defs.c" "$d/provider.c"
cp "$3" "$d/Caller.o"
cp "$4" "$d/Provider.o"
cp "$bin/lean" "$bin/lean-c-pair" "$bin/lean-link-scalar" "$bin/lean-object-scalar" "$bin/lean-assemble-scalar" "$out/"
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
for k in Different Nonzero
do
    case "$k" in
        Different) fn=lp_mathlib_List_signVariations___redArg___lam__0 ;;
        Nonzero) fn=lp_mathlib_List_signVariations___redArg___lam__1 ;;
    esac
    "$out/lean-c-pair" --asm "$fn" "$d/input.c" "$d/provider.c" >"$out/$k.s"
    "$out/lean-c-pair" --object "$fn" "$d/input.c" "$d/provider.c" "$d/$k.o"
    "$out/lean" --assemble-u64 "$out/$k.s" "$d/again-$k.o"
    cmp "$d/$k.o" "$d/again-$k.o"
    objcopy --redefine-sym "lean_u64_eval=$k"_lean_u64_eval "$d/$k.o" "$d/$k-gnu.o"
    set -- "$@" "$d/$k-gnu.o"
done
ld -m elf_x86_64 -s --build-id=none -z noexecstack -T "$src/../Scalar.ld" -o "$d/gnu" "$d/Entry.o" "$@"
ld -m elf_x86_64 -s --gc-sections --build-id=none -z noexecstack -e _start -o "$d/reference" "$d/Entry.o" "$d/Reference.o" "$d/Caller.o" "$d/Provider.o"
"$d/reference" --all >"$d/original.txt"
"$d/Link" "$out/signs" "$d/Entry.o" Different "$d/Different.o" Nonzero "$d/Nonzero.o"
cmp "$out/signs" "$d/gnu"
"$out/signs" --all >"$d/actual.txt"
cmp "$d/original.txt" "$d/actual.txt"
"$d/Link" "$d/swapped" "$d/Entry.o" Different "$d/Nonzero.o" Nonzero "$d/Different.o"
rc=0
"$d/swapped" --all >"$d/wrong.txt" || rc=$?
test "$rc" = 3 && test ! -s "$d/wrong.txt" || exit 1
"$out/signs"
"$out/signs" --trace +0-++-
echo 'PASS - original C objects vs. paired functions and native Linux linker'
