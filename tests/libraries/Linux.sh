#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
test "$#" = 0 || exit 2
cd "$(dirname "$0")"
out=$(mktemp -d ./Libraries-Linux-XXXXXX)
echo "Results in $out"
report="$out/Report.txt"
sha256sum -c Core.sha256 >"$out/Digests.log"
echo 'PASS - offline inputs.' >"$report"
check() {
    printf '%s  %s\n' "$1" "$2" | sha256sum -c -
}
mkdir "$out/Windows" "$out/Linux"
n=0
while read -r t k h
do
    Linux/lean-reloc build "Sources/$t/$k.s" "$out/$t/$k.o"
    check "$h" "$out/$t/$k.o"
    n=$((n+1))
done < Objects.txt
test "$n" = 11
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
rel="$tools/lean-library"
while read -r t k h
do
    "$rel" dump "$out/$t/$k.o" "$out/$t/$k.s"
    cmp "Sources/$t/$k.s" "$out/$t/$k.s"
done < Objects.txt
echo 'PASS - 11 objects, three ELF tools and both Linux seeds.' >>"$report"
mkdir "$out/Inputs"
n=0
while read -r size h name
do
    echo "Building $name"
    "$rel" archive "$size" "$h" "Library/$name.s" "$out/Inputs/$name"
    check "$h" "$out/Inputs/$name"
    printf '%s  %s\n' "$h" "$name" >>"$report"
    n=$((n+1))
done < Libraries.txt
test "$n" = 32
echo 'PASS - all 32 inputs, 14001 members and 66062337 bytes matched.' >>"$report"
bad="$out/Rejected.o"
reject() {
    if "$rel" archive "$@" >>"$out/Refusals.log" 2>&1; then exit 1; else test "$?" = 1; fi
    test ! -e "$bad"
}
read -r size h name < Example.txt
reject "$size" "$h" Changed.txt "$bad"
reject "$size" "$h" Legacy.txt "$bad"
reject "$size" 0000000000000000000000000000000000000000000000000000000000000000 "Library/$name.s" "$bad"
reject "$size" "$h" "Library/$name.s" "$out/Inputs/$name"
check "$h" "$out/Inputs/$name"
echo 'PASS - four expected refusals. Existing files preserved.' >>"$report"
grep '^PASS - ' "$report"
