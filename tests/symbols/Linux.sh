#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
test "$#" = 0 || exit 2
cd "$(dirname "$0")"
out=$(mktemp -d ./Symbols-Linux-XXXXXX)
echo "Results in $out"
report="$out/Report.txt"
sha256sum -c Core.sha256 >"$out/Digests.log"
echo 'PASS - offline inputs.' >"$report"
check() {
    printf '%s  %s\n' "$1" "$2" | sha256sum -c -
}
mkdir "$out/Windows" "$out/Linux" "$out/Examples" "$out/Boot"
boot="$out/Boot"
for k in symbol inflate sha256
do
    Linux/lean-reloc build "Boot/Linux/$k.s" "$boot/$k.o"
done
Linux/lean-link-elf --expect 5e207633d17a285a60d83a5270efea966baadf57f1952170054983ab94eb71cd _start "$boot/lean-symbol" "$boot/symbol.o" "$boot/inflate.o" "$boot/sha256.o"
echo 'PASS - symbol assembler bootstrapped.' >>"$report"
n=0
while read -r t k h
do
    "$boot/lean-symbol" build "Sources/$t/$k.s" "$out/$t/$k.o"
    check "$h" "$out/$t/$k.o"
    n=$((n+1))
done < Objects.txt
test "$n" = 13
tools="$out/Linux"
link_program() {
    set -- "$tools/$a.o"
    if [ -n "$b" ]; then set -- "$@" "$tools/$b.o"; fi
    if [ -n "$c" ]; then set -- "$@" "$tools/$c.o"; fi
    Linux/lean-link-elf --expect "$h" _start "$tools/$app" "$@"
}
n=0
while read -r t app h a b c
do
    [ "$t" = Linux ] || continue
    link_program
    if test -e "Linux/$app"; then cmp "Linux/$app" "$tools/$app"; fi
    n=$((n+1))
done < Programs.txt
test "$n" = 3
rel="$tools/lean-symbol"
while read -r t k h
do
    "$rel" dump "$out/$t/$k.o" "$out/$t/$k.s"
    cmp "Sources/$t/$k.s" "$out/$t/$k.s"
done < Objects.txt
cmp "$boot/lean-symbol" "$rel"
echo 'PASS - 13 objects, three ELF tools and both Linux seeds.' >>"$report"
n=0
while read -r name h
do
    "$rel" build "$name.s" "$out/$name.o"
    check "$h" "$out/$name.o"
    "$rel" check "$out/$name.o" "$name.s"
    printf '%s  %s.o\n' "$h" "$name" >>"$report"
    n=$((n+1))
done < Examples.txt
test "$n" = 24
echo 'PASS - 16 original objects, two callers, two Mathlib modules and four function tables.' >>"$report"
n=0
while read -r t k app h mask
do
    [ "$t" = Linux ] || continue
    "$tools/lean-link-elf" --expect "$h" _start "$tools/$app" "$tools/Main.o" "$tools/$k.o"
    check "$h" "$tools/$app"
    if "$tools/$app"; then exit 1; else test "$?" = "$mask"; fi
    echo "$app $mask" >>"$report"
    n=$((n+1))
done < Programs-Demo.txt
test "$n" = 2
echo 'PASS - two changed bytes. Linux sum mask 150 and carry mask 232.' >>"$report"
bad="$out/Rejected.o"
reject() {
    if "$rel" "$@" >>"$out/Refusals.log" 2>&1; then exit 1; else test "$?" = 1; fi
    test ! -e "$bad"
}
for k in BadIndex BadNote Legacy Truncated
do
    reject build "$k.txt" "$bad"
done
reject check "$tools/Original.o" Linux/Swapped.s
reject build Linux/Original.s "$tools/Swapped.o"
"$rel" check "$tools/Swapped.o" Linux/Swapped.s
echo 'PASS - six expected refusals. Existing files preserved.' >>"$report"
grep '^PASS - ' "$report"
