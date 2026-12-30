#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Check-XXXXXXXX)
printf 'Output in %s\n' "$out"
for k in Lean216 lean lean-assemble-scalar lean-link-library lean-c-tags lean-c-ctz lean-c-pair lean-c-chars lean-c-closed
do
    cp "Linux/$k" "$out/"
    chmod +x "$out/$k"
done
"$out/lean-assemble-scalar" Linux/Records/Entry.s "$out/Entry.o"
"$out/lean-assemble-scalar" Linux/Records/Link.s "$out/Link.o"
cd "$out"
set --
while read -r key tool name path extra
do
    if [ "$extra" = "-" ]; then
        "./lean-c-$tool" --asm "$name" "../C/$path" >"$key.s"
        "./lean-c-$tool" --object "$name" "../C/$path" "$key.direct.o"
    else
        "./lean-c-$tool" --asm "$name" "../C/$path" "../C/$extra" >"$key.s"
        "./lean-c-$tool" --object "$name" "../C/$path" "../C/$extra" "$key.direct.o"
    fi
    cmp "$key.s" "../Linux/Records/$key.s"
    ./lean --assemble-u64 "$key.s" "$key.o"
    cmp "$key.o" "$key.direct.o"
    set -- "$@" "$key" "$key.o"
done < ../Linux/Jobs.txt
test "$#" -eq 424
echo 'PASS - 212 original C exports, assembler records and ELF objects.'
./lean-link-library Restored Entry.o "$@"
cmp Restored Lean216
sha256sum -c ../Linux/Native.txt
./Restored --test
./Restored --list >Actual.txt
cmp Actual.txt ../Index.txt
./Restored --batch ../Examples.txt >Examples.txt
cmp Examples.txt ../Expected.txt
./Restored --batch ../Control/Inputs.txt >Observed.txt
cmp Observed.txt ../Control/Golden.txt
rc=0
./Restored --batch ../Control/Rejected.txt >Empty.txt 2>Reason.txt || rc=$?
test "$rc" -eq 7 && test ! -s Empty.txt || exit 1
echo 'PASS - all 216 IDs, 16324 reference results and atomic batch rejection.'
