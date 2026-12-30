#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS.txt >/dev/null
out=$(mktemp -d ./Check-XXXXXXXX)
printf 'Results in %s\n' "$out"
cp Linux/lean-assemble Linux/lean-object Linux/lean-axioms "$out/"
chmod +x "$out/"*
for obj in axioms pack-sha256
do
    "$out/lean-assemble" "Sources/Linux/$obj.s" "$out/$obj.o"
    "$out/lean-object" --image "$out/$obj.o" "$out/$obj.s"
    cmp "Sources/Linux/$obj.s" "$out/$obj.s"
done
tool=$out/lean-axioms
if command -v ld >/dev/null; then
    ld -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s -o "$out/linked" "$out/axioms.o" "$out/pack-sha256.o"
    cmp "$out/lean-axioms" "$out/linked"
    tool=$out/linked
    echo 'PASS - linked ELF matches the packaged tool.'
else
    echo 'GNU ld unavailable. Testing the packaged tool after object reassembly.'
fi
for k in Init Mathlib Lake Leanc LeanChecker LeanExport LeanIR
do
    "$tool" --digest "Graphs/$k.bin" >"$out/$k.txt"
    cmp "Expected/$k.txt" "$out/$k.txt"
    echo "PASS - $k results match the reference."
done
"$tool" --table Graphs/Init.bin >"$out/Init.tsv"
"$tool" --show 965 Graphs/Mathlib.bin >"$out/Add.tsv"
"$tool" --find List.zipWith.eq_def Graphs/Mathlib.bin >"$out/Same.tsv"
"$tool" --show 1730 Graphs/Lake.bin >"$out/Other.tsv"
"$tool" --path 1438 Classical.choice Graphs/Mathlib.bin >"$out/Choice.tsv"
"$tool" --path 213440 Classical.choice Graphs/Mathlib.bin >"$out/Prime.tsv"
"$tool" --path 7 Quot.sound Graphs/Init.bin >"$out/Quot.tsv"
"$tool" --path 240 propext Graphs/Init.bin >"$out/Ext.tsv"
"$tool" --routes Classical.choice Graphs/Mathlib.bin >"$out/Routes.bin"
test "$(sha256sum "$out/Routes.bin" | cut -d' ' -f1)" = "$(cat Expected/Next.sha256)"
for k in Init Add Same Other Choice Prime Quot Ext
do
    cmp "$out/$k.tsv" "Expected/$k.tsv"
done
cat "$out/Prime.tsv"
rc=0
"$tool" --path 1730 Classical.choice Graphs/Lake.bin >"$out/None.tsv" 2>"$out/Miss.txt" || rc=$?
test "$rc" = 1 && test ! -s "$out/None.tsv" || exit 1
rc=0
"$tool" --masks Expected/Init.tsv >"$out/Bad.bin" 2>"$out/Format.txt" || rc=$?
test "$rc" = 4 && test ! -s "$out/Bad.bin" || exit 1
echo 'PASS - seven graphs, eight reports, batch routes and two refusals.' >"$out/Report.txt"
cat "$out/Report.txt"
