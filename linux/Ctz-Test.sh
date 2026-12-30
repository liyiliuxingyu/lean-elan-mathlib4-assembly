#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Check-XXXXXXXX)
printf 'Output in %s\n' "$out"
cp Linux/lean Linux/lean-c-ctz "$out/"
chmod +x "$out/lean" "$out/lean-c-ctz"
tool=$out/lean-c-ctz
driver=$out/lean
src=Batteries/Data/Float/Basic.c
build() {
    d=$out/W$1
    mkdir "$d"
    "$tool" --asm "$2" "$src" >"$d/Code.s"
    cmp "Selected/Linux/Ctz$1.s" "$d/Code.s"
    "$tool" --object "$2" "$src" "$d/Direct.o"
    cmp "Selected/Linux/Ctz$1.o" "$d/Direct.o"
    "$driver" --disassemble-u64-o "$d/Direct.o" >"$d/Recovered.s"
    cmp "$d/Code.s" "$d/Recovered.s"
    "$driver" --assemble-u64 "$d/Recovered.s" "$d/Again.o"
    cmp "$d/Direct.o" "$d/Again.o"
    "$tool" --program "$2" "$src" "$d/Direct"
    "$driver" --link-u64-o "$d/Again.o" "$d/Linked"
    cmp "$d/Linked" "$d/Direct"
    cmp "$d/Linked" "Linux/Ctz$1"
    chmod +x "$d/Linked"
    rc=0
    "$tool" --object "${2}___boxed" "$src" "$d/bad.o" 2>"$d/Rejected.txt" || rc=$?
    test "$rc" = 1
    test ! -e "$d/bad.o"
}
build 64 lp_batteries___private_Batteries_Data_Float_Basic_0__Float_toRatParts_x27_trailingZeros
build 32 lp_batteries___private_Batteries_Data_Float_Basic_0__Float32_toRatParts_x27_trailingZeros
for file in Examples.txt Expected.txt; do
    case $file in
        Examples.txt) count=16; pin=88448436a2e578710edf74b0a8e38d7213fe69df314f6d01342dffad966accdc ;;
        Expected.txt) count=576; pin=7643176b5094404249be7181f1654a70a9ad058c7707a114b91fb8d10c0d9092 ;;
    esac
    rows=$(wc -l < "$file")
    if [ "$rows" -ne "$count" ]; then
        echo "Wrong row count for $file: $rows" >&2
        exit 1
    fi
    printf '%s  %s\n' "$pin" "$file" | sha256sum -c -
    i=0
    while read -r width x c expected; do
        case $width in 64|32) ;; *) exit 1 ;; esac
        actual=$("$out/W$width/Linked" "$x" "$c")
        test "$actual" = "$expected"
        i=$((i+1))
        printf '%s %s %s %s\n' "$width" "$x" "$c" "$actual" >> "$out/$file"
    done < "$file"
    test "$i" = "$count"
    cmp "$file" "$out/$file"
done
echo 'PASS - ELF assembly, two programs, 576 Lean results and 16 edges, two boxed refusals.'
