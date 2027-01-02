#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Check-XXXXXXXX)
echo "Results in $out"
sha256sum -c SHA256SUMS.txt >"$out/Hashes.txt"
echo "PASS - all recorded hashes match." >"$out/Report.txt"
for k in Runtime Run Shared Stress; do
    Linux/lean-fieldview build "Linux/$k.field64" "$out/$k.o"
    cmp "Linux/$k.o" "$out/$k.o"
done
echo "PASS - all four ELF objects reconstructed." >>"$out/Report.txt"
for k in Object Listing; do
    "Linux/$k" >"$out/$k.txt"
    cmp Expected.txt "$out/$k.txt"
    echo "$k" >>"$out/Report.txt"
    cat "$out/$k.txt" >>"$out/Report.txt"
    for n in 0 511 512 1516 3290 6929 7480 9662; do
        "Linux/$k" "$n" >"$out/$k-$n.txt"
        cmp "Example/Row$n.txt" "$out/$k-$n.txt"
    done
done
echo "PASS - row samples agree." >>"$out/Report.txt"
for k in Stress Shared; do
    "Linux/$k" >"$out/$k.txt"
    cmp "Example/$k.txt" "$out/$k.txt"
    cat "$out/$k.txt" >>"$out/Report.txt"
done
cc=Linux/lean-c-apply
"$cc" --pick 218 C/C006.batch "$out/Test.c"
for t in coff elf; do
    "$cc" "--$t" "$out/Test.c" "$out/$t.o"
    "$cc" --recover "$out/$t.o" "$out/$t.s"
    "$cc" --assemble "$out/$t.s" "$out/$t.back"
    cmp "$out/$t.o" "$out/$t.back"
    cmp "Example/$t.s" "$out/$t.s"
done
echo "PASS - both formats rebuilt from assembly." >>"$out/Report.txt"
echo "PASS - all native runtime tests completed." >>"$out/Report.txt"
cat "$out/Report.txt"
