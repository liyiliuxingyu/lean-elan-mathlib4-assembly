#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
export LC_ALL=C
umask 077
out=$(mktemp -d ./Inspect-Linux-XXXXXX)
echo "Test folder $out"
sha256sum -c SHA256SUMS.txt
for part in fieldview inflate sha256
do
    ./Linux/lean-fields build "Linux/$part.s" "$out/$part.o"
done
exe=$out/lean-fieldview
./Linux/lean-link-elf --expect eb8832c6471f73985fbd28da364e7e592df900e52175142f724a6425cb816c0e _start "$exe" "$out/fieldview.o" "$out/inflate.o" "$out/sha256.o"
echo "PASS - built and linked the static viewer." > "$out/Report.txt"
count=0
while read -r profile short object listing
do
    key=$out/$profile-$short
    src=$profile/$short.s
    "$exe" build "$src" "$key.o"
    "$exe" dump "$key.o" "$key.s"
    cmp "$src" "$key.s"
    "$exe" list "$key.o" "$key.txt"
    printf '%s  %s\n' "$object" "$key.o" "$listing" "$key.txt" | sha256sum -c -
    count=$((count+1))
done < Samples.txt
test "$count" -eq 6
echo "PASS - all six objects, exact assembly texts and listings." >> "$out/Report.txt"
for profile in Linux Windows
do
    test "$(cmp -l "$out/$profile-Basic.o" "$out/$profile-Modified.o" | wc -l)" -eq 1
done
if "$exe" list Samples.txt "$out/Invalid.txt"; then exit 1; fi
test ! -e "$out/Invalid.txt"
echo "PASS - two single-byte differences and invalid input refusal." >> "$out/Report.txt"
cat "$out/Report.txt"
