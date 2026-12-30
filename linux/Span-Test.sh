#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Check-XXXXXXXX)
printf 'Results in %s\n' "$out"
cp Linux/lean-assemble Linux/lean-object Linux/lean-span "$out/"
chmod +x "$out/"*
for obj in span pack-sha256
do
    "$out/lean-assemble" "Sources/Linux/$obj.s" "$out/$obj.o"
    "$out/lean-object" --image "$out/$obj.o" "$out/$obj.s"
    cmp "Sources/Linux/$obj.s" "$out/$obj.s"
done
tool=$out/lean-span
if command -v ld >/dev/null; then
    ld -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s -o "$out/linked" "$out/span.o" "$out/pack-sha256.o"
    cmp "$out/lean-span" "$out/linked"
    tool=$out/linked
    echo 'PASS - linked ELF matches the packaged tool.'
else
    echo 'GNU ld unavailable. Testing the packaged tool after object reassembly.'
fi
"$out/lean-object" Linux/Basic.o "$out/Recovered.s"
cmp "$out/Recovered.s" Linux/Recovered.s
"$out/lean-assemble" "$out/Recovered.s" "$out/Basic.o"
cmp "$out/Basic.o" Linux/Basic.o
for target in Windows Linux
do
    "$tool" --table "$target/Basic.o" >"$out/$target.tsv"
    cmp "$out/$target.tsv" "$target/Functions.tsv"
    "$tool" --find xor3 "$target/Basic.o" >"$out/$target-find.tsv"
    cmp "$out/$target-find.tsv" "$target/Find.tsv"
    "$tool" --show lp_mathlib_Bool_xor3 "$target/Basic.o" >"$out/$target.txt"
    cmp "$out/$target.txt" "$target/Code.txt"
    cat "$out/$target.txt"
done
rc=0
"$tool" --show xor3 Windows/Basic.o >"$out/None.tsv" 2>"$out/Miss.txt" || rc=$?
test "$rc" = 1 && test ! -s "$out/None.tsv" || exit 1
rc=0
"$tool" --table Basic.c >"$out/Bad.tsv" 2>"$out/Bad.txt" || rc=$?
test "$rc" = 4 && test ! -s "$out/Bad.tsv" || exit 1
echo 'PASS - lean-span COFF and ELF, nine labels per module and two refusals.' >"$out/Report.txt"
cat "$out/Report.txt"
