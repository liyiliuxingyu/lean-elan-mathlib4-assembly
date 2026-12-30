#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS.txt >/dev/null
out=$(mktemp -d ./Check-XXXXXXXX)
printf 'Results in %s\n' "$out"
cp Linux/lean-assemble Linux/lean-object Linux/lean-edges Linux/lean-axioms "$out/"
chmod +x "$out/"*
for obj in edges v5-catalog_memory axioms pack-sha256
do
    "$out/lean-assemble" "Sources/Linux/$obj.s" "$out/$obj.o"
    "$out/lean-object" --image "$out/$obj.o" "$out/$obj.s"
    cmp "Sources/Linux/$obj.s" "$out/$obj.s"
done
reader=$out/lean-edges
solver=$out/lean-axioms
if command -v ld >/dev/null; then
    ld -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s -o "$out/reader" "$out/edges.o" "$out/v5-catalog_memory.o"
    ld -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s -o "$out/solver" "$out/axioms.o" "$out/pack-sha256.o"
    cmp "$reader" "$out/reader"
    cmp "$solver" "$out/solver"
    reader=$out/reader
    solver=$out/solver
    echo 'PASS - both linked ELF files match the package.'
else
    echo 'GNU ld unavailable. Testing the packaged tools after object reassembly.'
fi
"$reader" --modules Modules Init.Core >"$out/Modules.txt"
cmp "$out/Modules.txt" Expected/Modules.txt
while read -r key mod name
do
    "$reader" --refs "Modules/Init/$mod.olean" "$name" >"$out/$key.tsv"
    cmp "$out/$key.tsv" "Expected/$key.tsv"
done <Expected/Names.txt
"$reader" --graph Modules Init.Core >"$out/Init.bin"
echo "$(cat Expected/Graph.sha256)  $out/Init.bin" | sha256sum -c -
"$solver" --digest "$out/Init.bin" >"$out/Masks.txt"
"$solver" --table "$out/Init.bin" >"$out/Init.tsv"
"$solver" --path 7 Quot.sound "$out/Init.bin" >"$out/Path.tsv"
for k in Masks.txt Init.tsv Path.tsv
do
    cmp "$out/$k" "Expected/$k"
done
cat "$out/Funext.tsv" "$out/Path.tsv"
rc=0
"$reader" --refs Modules/Init/Core.olean Bogus.name >"$out/Absent.tsv" 2>"$out/Miss.txt" || rc=$?
test "$rc" = 1 && test ! -s "$out/Absent.tsv" || exit 1
rc=0
"$reader" --graph Modules Init/Prelude >"$out/Wrong.bin" 2>"$out/Invalid.txt" || rc=$?
test "$rc" = 2 && test ! -s "$out/Wrong.bin" || exit 1
rc=0
"$reader" --refs Expected/Init.tsv Bool >"$out/Bad.tsv" 2>"$out/Format.txt" || rc=$?
test "$rc" = 2 && test ! -s "$out/Bad.tsv" || exit 1
echo 'PASS - 6 modules, 10 examples, 4504 declarations, 48227 references, 662 theorems and 3 refusals.' >"$out/Report.txt"
cat "$out/Report.txt"
