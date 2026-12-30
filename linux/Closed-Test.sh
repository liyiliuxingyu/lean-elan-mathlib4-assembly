#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Check-XXXXXXXX)
printf 'Output in %s\n' "$out"
cp Linux/lean Linux/lean-c-closed "$out/"
chmod +x "$out/lean" "$out/lean-c-closed"
tool=$out/lean-c-closed
driver=$out/lean
build() {
    d=$out/W$1
    mkdir "$d"
    "$tool" --asm "$2" "$src" >"$d/Code.s"
    cmp "Selected/Linux/$1.s" "$d/Code.s"
    "$tool" --object "$2" "$src" "$d/Direct.o"
    cmp "Selected/Linux/$1.o" "$d/Direct.o"
    "$driver" --disassemble-u64-o "$d/Direct.o" >"$d/Recovered.s"
    cmp "$d/Code.s" "$d/Recovered.s"
    "$driver" --assemble-u64 "$d/Recovered.s" "$d/Again.o"
    cmp "$d/Direct.o" "$d/Again.o"
    "$tool" --program "$2" "$src" "$d/Direct"
    "$driver" --link-u64-o "$d/Again.o" "$d/Linked"
    cmp "$d/Linked" "$d/Direct"
    cmp "$d/Linked" "Linux/$1"
    chmod +x "$d/Linked"
    rc=0
    "$tool" --object "${2}___boxed" "$src" "$d/bad.o" 2>"$d/Rejected.txt" || rc=$?
    test "$rc" = 1
    test ! -e "$d/bad.o"
}
src=Mathlib/Basic/Sign/Defs.c
build SignCmp lp_mathlib_SignType_instLinearOrder___lam__2
src=ProofWidgets/Data/Html/Jsx.c
build JsxChar lp_proofwidgets_ProofWidgets_Jsx_jsxText___lam__2
for a in 0 1 2; do
    for b in 0 1 2; do
        result=$("$out/WSignCmp/Linked" "$a" "$b")
        printf '%s %s %s\n' "$a" "$b" "$result"
    done
done >"$out/Actual.txt"
for u in 36 60 62 123 125 0 32 47 65 945 1114111 4294967295 4294967332; do
    result=$("$out/WJsxChar/Linked" "$u")
    printf '%s %s\n' "$u" "$result"
done >>"$out/Actual.txt"
cmp "$out/Actual.txt" Expected/Cases.txt
test "$(wc -l <"$out/Actual.txt")" -eq 22
echo "PASS - ELF, all 22 answers and both closed programs"
