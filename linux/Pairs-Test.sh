#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Check-XXXXXXXX)
printf 'Output in %s\n' "$out"
cp Linux/lean Linux/lean-c-pair "$out/"
chmod +x "$out/"*
tool=$out/lean-c-pair
driver=$out/lean
compile() {
    dir=$out/$1
    mkdir "$dir"
    "$tool" --asm "$2" "$3" "$4" >"$dir/Code.s"
    cmp "$dir/Code.s" "Selected/Linux/$1.s"
    "$tool" --object "$2" "$3" "$4" "$dir/Direct.o"
    "$driver" --disassemble-u64-o "$dir/Direct.o" >"$dir/Recovered.s"
    cmp "$dir/Code.s" "$dir/Recovered.s"
    "$driver" --assemble-u64 "$dir/Recovered.s" "$dir/Rebuilt.o"
    cmp "$dir/Direct.o" "$dir/Rebuilt.o"
    cmp "$dir/Direct.o" "Selected/Linux/$1.o"
    "$tool" --program "$2" "$3" "$4" "$dir/Program"
    "$driver" --link-u64-o "$dir/Rebuilt.o" "$dir/Linked"
    cmp "$dir/Program" "$dir/Linked"
    cmp "$dir/Program" "Linux/$1"
    status=0
    "$tool" --program "$2" "$3" "$5" "$dir/Bad" 2>"$dir/Wrong.txt" || status=$?
    test "$status" -eq 1 && test ! -e "$dir/Bad" && test -s "$dir/Wrong.txt" || exit 1
    echo "PASS - $1 assembly, ELF64 and executable." >>"$out/Report.txt"
}
expect() {
    file=$out/$1/Result.txt
    name=$1
    want=$2
    shift 2
    "$out/$name/Linked" "$@" >"$file"
    cmp "$file" "Expected/$want.txt"
}
compile TraceFailure lp_mathlib___private_Init_Data_Array_Basic_0__Array_forIn_x27Unsafe_loop___at___00__private_Mathlib_Tactic_DefEqAbuse_0__Mathlib_Tactic_DefEqAbuse_analyzeTraces_spec__0___lam__0 Mathlib/Tactic/DefEqAbuse.c Lean/Message.c Mathlib/Basic/Sign/Defs.c
compile TraceSuccess lp_mathlib___private_Init_Data_Array_Basic_0__Array_forIn_x27Unsafe_loop___at___00__private_Mathlib_Tactic_DefEqAbuse_0__Mathlib_Tactic_DefEqAbuse_analyzeTraces_spec__0___lam__1 Mathlib/Tactic/DefEqAbuse.c Lean/Message.c Mathlib/Basic/Sign/Defs.c
compile Different lp_mathlib_List_signVariations___redArg___lam__0 Mathlib/Data/List/SignVariations.c Mathlib/Basic/Sign/Defs.c Lean/Message.c
compile Nonzero lp_mathlib_List_signVariations___redArg___lam__1 Mathlib/Data/List/SignVariations.c Mathlib/Basic/Sign/Defs.c Lean/Message.c
for n in 0 1 2
do
    expect TraceFailure "$((n == 1))" "$n"
    expect TraceSuccess "$((n == 0))" "$n"
    expect Nonzero "$((n != 0))" "$n"
    for m in 0 1 2
    do
        expect Different "$((n != m))" "$n" "$m"
    done
done
echo 'PASS - 18 results, four wrong providers refused.' >>"$out/Report.txt"
cat "$out/Report.txt"
