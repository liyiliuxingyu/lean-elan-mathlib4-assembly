#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Check-XXXXXXXX)
printf 'Output in %s\n' "$out"
cp Linux/lean-c-extern Linux/RootProbe "$out/"
chmod +x "$out/lean-c-extern" "$out/RootProbe"
tool=$out/lean-c-extern
check() {
    for format in coff elf; do
        case $format in
            coff) folder=Windows ;;
            elf) folder=Linux ;;
        esac
        key=$out/$1.$format
        "$tool" --asm-"$format" "$3" "$2" >"$key.s"
        cmp "$key.s" "Selected/$folder/$1.s"
        "$tool" --"$format" "$3" "$2" "$key.o"
        cmp "$key.o" "Selected/$folder/$1.o"
        "$tool" --recover "$key.o" "$key.recovered.s"
        cmp "$key.s" "$key.recovered.s"
        "$tool" --assemble "$key.recovered.s" "$key.again.o"
        cmp "$key.o" "$key.again.o"
    done
}
check Root Cache/IO.c lp_mathlib_Cache_IO_isMathlibRoot
check Empty Mathlib/CategoryTheory/PEmpty.c lp_mathlib_CategoryTheory_functorOfIsEmpty___at___00CategoryTheory_equivalenceOfIsEmpty___at___00CategoryTheory_emptyEquivalence_spec__0_spec__0___redArg___lam__0
check Semigroup Mathlib/Algebra/Group/Semigroup.c lp_mathlib_instSemigroupPEmpty___lam__0
check Fin Batteries/Data/Fin/Coding.c lp_batteries_Fin_decodeEmpty___redArg
cd "$out"
mkdir Absent Directory File Other Directory/Mathlib Other/Mathlib2
printf test >File/Mathlib
for d in Absent Directory File Other; do
    (cd "$d" && ../RootProbe >value)
    case $d in
        File|Directory) cmp "$d/value" ../Expected/1.txt ;;
        *) cmp "$d/value" ../Expected/0.txt ;;
    esac
done
for n in 1 2 3; do
    rc=0
    ./RootProbe "$n" || rc=$?
    test "$rc" = "$((90+n))"
done
echo 'PASS - 8 objects, 4 path cases and 3 nonreturning probes'
