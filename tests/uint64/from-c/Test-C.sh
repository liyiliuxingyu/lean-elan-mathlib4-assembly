#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Check-XXXXXXXX)
printf 'Results in %s\n' "$out"
cp Linux/lean Linux/lean-c-u64 "$out/"
chmod +x "$out/lean" "$out/lean-c-u64"
tool=$out/lean-c-u64
driver=$out/lean

compile() {
    dir=$out/$1
    mkdir "$dir"
    "$tool" --asm "$2" "$3" >"$dir/Code.s"
    "$tool" --object "$2" "$3" "$dir/Direct.o"
    "$driver" --disassemble-u64-o "$dir/Direct.o" >"$dir/Recovered.s"
    cmp "$dir/Code.s" "$dir/Recovered.s"
    "$driver" --assemble-u64 "$dir/Recovered.s" "$dir/Rebuilt.o"
    cmp "$dir/Direct.o" "$dir/Rebuilt.o"
    "$tool" --program "$2" "$3" "$dir/Program"
    "$driver" --link-u64-o "$dir/Rebuilt.o" "$dir/Linked"
    cmp "$dir/Linked" "$dir/Program"
}

compile Mix l_mix Example/Arith.c
compile Changed l_mix Example/Changed.c
compile Six l_six Example/Arith.c
compile Quotient l_quotient Example/Arith.c
test "$("$out/Mix/Linked" 7 2)" = 22
test "$("$out/Changed/Linked" 7 2)" = 32
test "$("$out/Six/Linked" 2 3 5 7 11 13)" = 133
test "$("$out/Quotient/Linked" 17 0)" = 17
test "$("$out/Quotient/Linked" 17 3)" = 7
if cmp -s "$out/Mix/Direct.o" "$out/Changed/Direct.o"; then exit 1; fi
"$driver" --compile-u64-exe Example/Mix.lean "$out/Original"
test "$("$out/Original" 7 2)" = 22
for sym in l_guarded l_nested l_missing
do
    rc=0
    "$tool" --program "$sym" Example/Arith.c "$out/Bad" 2>"$out/$sym.txt" || rc=$?
    test "$rc" = 1
    test -s "$out/$sym.txt"
    test ! -f "$out/Bad"
done
echo 'PASS - generated C to ELF, four assembly and link checks, results 22 and 32, six arguments, division by zero and three rejections.'
