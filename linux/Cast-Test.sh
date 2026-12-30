#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Check-XXXXXXXX)
printf 'Output in %s\n' "$out"
cp Linux/lean Linux/lean-c-tags "$out/"
chmod +x "$out/lean" "$out/lean-c-tags"
tool=$out/lean-c-tags
driver=$out/lean
key=lp_mathlib_Mathlib_Tactic_DepRewrite_instDecidableLECastMode
src=Mathlib/Tactic/DepRewrite.c
"$tool" --asm "$key" "$src" >"$out/Code.s"
cmp Selected/Linux/CastMode.s "$out/Code.s"
"$tool" --object "$key" "$src" "$out/Direct.o"
cmp Selected/Linux/CastMode.o "$out/Direct.o"
"$driver" --disassemble-u64-o "$out/Direct.o" >"$out/Recovered.s"
cmp "$out/Code.s" "$out/Recovered.s"
"$driver" --assemble-u64 "$out/Recovered.s" "$out/Again.o"
cmp "$out/Direct.o" "$out/Again.o"
"$tool" --program "$key" "$src" "$out/Direct"
"$driver" --link-u64-o "$out/Again.o" "$out/Linked"
cmp "$out/Linked" "$out/Direct"
cmp "$out/Linked" Linux/CastMode
chmod +x "$out/Linked"
check() {
    "$out/Linked" "$1" "$2" > "$out/value-$1-$2"
    cmp "$out/value-$1-$2" "Expected/$3.txt"
}
for a in 0 1; do
    for b in 0 1; do
        actual=$("$out/Linked" "$a" "$b")
        printf '%s %s %s\n' "$a" "$b" "$actual" >> "$out/Rows.txt"
    done
done
cmp Expected.txt "$out/Rows.txt"
check 2 0 0
check 255 255 1
check 256 0 1
check 257 256 0
rc=0
"$tool" --object lp_mathlib_Mathlib_Tactic_DepRewrite_CastMode_toNat "$src" "$out/bad.o" 2>"$out/Rejected.txt" || rc=$?
test "$rc" = 1
test ! -e "$out/bad.o"
echo 'PASS - ELF assembly and program, four Lean cases, byte controls and object refusal.'
