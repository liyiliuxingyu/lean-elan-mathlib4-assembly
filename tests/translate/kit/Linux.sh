#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
CDPATH=''
cd "$(dirname "$0")"
umask 077
out=$(mktemp -d ./Check-XXXXXXXX)
echo "Results in $out"
sha256sum -c SHA256SUMS.txt >"$out/Hashes.txt"
echo "PASS - all recorded hashes match." >"$out/Report.txt"
cc=Linux/lean-c-apply
for t in coff elf; do
    "$cc" "--$t" Example/Input.c "$out/$t.o"
    "$cc" --recover "$out/$t.o" "$out/$t.s"
    "$cc" --assemble "$out/$t.s" "$out/$t.back"
    cmp "$out/$t.o" "$out/$t.back"
    cmp "Example/$t.s" "$out/$t.s"
done
cmp Windows/Translation.o "$out/coff.o"
cmp Linux/Translation.o "$out/elf.o"
echo "PASS - two object formats and two assembly round trips." >>"$out/Report.txt"
for k in Driver Runtime Translation Back; do
    Linux/lean-fieldview build "Linux/$k.field64" "$out/$k.o"
    cmp "Linux/$k.o" "$out/$k.o"
done
echo "PASS - all four ELF objects reconstructed." >>"$out/Report.txt"
for k in Object Listing; do
    "Linux/$k" >"$out/$k.txt"
    cmp Example/Default.txt "$out/$k.txt"
    "Linux/$k" 00001 -00 -7 -10 >"$out/$k-Signed.txt"
    cmp Example/Signed.txt "$out/$k-Signed.txt"
    code=0
    "Linux/$k" -42 19 10 >"$out/$k-Prefix.txt" || code=$?
    test "$code" = 2
    cmp Example/Prefix.txt "$out/$k-Prefix.txt"
    for x in -23171 +3 x 1.1 - ''; do
        code=0
        "Linux/$k" "$x" 0 >"$out/$k-Bad.txt" || code=$?
        test "$code" = 2
        test ! -s "$out/$k-Bad.txt"
    done
done
cat "$out/Listing.txt" >>"$out/Report.txt"
echo "PASS - both translation programs and invalid argument checks." >>"$out/Report.txt"
cat "$out/Report.txt"
