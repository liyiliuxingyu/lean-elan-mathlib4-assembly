#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
test "$#" -le 1 || exit 2
cd "$(dirname "$0")"
out=$(mktemp -d ./Fields-Linux-XXXXXX)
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
    Linux/lean-fields build "Sources/$t/$k.s" "$out/$t/$k.o"
    check "$h" "$out/$t/$k.o"
    n=$((n+1))
done < Objects.txt
test "$n" = 17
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
test "$n" = 5
rel="$tools/lean-fieldlib"
while read -r t k h
do
    "$rel" dump "$out/$t/$k.o" "$out/$t/$k.s"
    cmp "Sources/$t/$k.s" "$out/$t/$k.s"
done < Objects.txt
echo 'PASS - 17 objects, five ELF tools and both Linux seeds.' >>"$report"
n=0
while read -r name hash
do
    "$rel" build "Startup/$name.s" "$out/$name.o"
    check "$hash" "$out/$name.o"
    "$rel" dump "$out/$name.o" "$out/$name.s"
    cmp "Startup/$name.s" "$out/$name.s"
    n=$((n+1))
done < Startup/Objects.txt
test "$n" = 3
cp Startup/Scrt1.s "$out/Bad.s"
echo X >>"$out/Bad.s"
if "$rel" build "$out/Bad.s" "$out/Rejected.o" 2>"$out/Refused.log"; then exit 1; else test "$?" = 1; fi
test ! -e "$out/Rejected.o"
echo 'PASS - 81 startup relocations. Modified source rejected.' >>"$report"
fixed="$tools/lean-fieldpack"
linker="$tools/lean-link-pie"
for t in Windows Linux
do
    box="$out/$t/Box"
    copy="$out/$t/Export"
    "$fixed" "Sample/$t" "$box"
    if "$fixed" "Sample/$t" "$box" 2>>"$out/Refused.log"; then exit 1; else test "$?" = 1; fi
    "$fixed" --export "$box" "$copy"
    cmp "Sample/$t/ASSEMBLY.json" "$copy/ASSEMBLY.json"
    "$fixed" --check "$copy"
done
echo 'PASS - 28 modules and both catalogs matched. Existing outputs preserved.' >>"$report"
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
if test "${1-}" = --full; then
    echo 'Checking the complete manifest and building all 12120 modules and 172 support objects'
    sha256sum -c SHA256SUMS.txt >"$out/Full.log"
    nat="$out/Native"
    sup="$out/Support"
    "$fixed" Modules "$nat"
    "$fixed" --images Runtime "$sup"
    mkdir "$out/bin"
    echo 'PASS - modules, archives, runtime and three startup objects.' >>"$report"
    while read -r group name unit hash
    do
        echo "Linking $name"
        case "$group" in
            shell) set -- "$sup/lean.o" "$sup/shell.o" ;;
            everything) set -- "$sup/Everything.o" ;;
            *) set -- "$nat/programs/$unit.o" ;;
        esac
        "$linker" "Profiles/$group.layout" "$out/bin/$name" \
            "$out/Scrt1.o" "$out/crti.o" "$sup/dso-handle.o" "$@" "$sup/platform.o" \
            "$nat/libLeanAsm.a" "$sup/libLeanCoreAsm.a" "$sup/libLeanRuntimeAsm.a" \
            "$sup/libCadicalAsm.a" "$out/crtn.o"
        printf '%s  %s\n' "$hash" "$out/bin/$name" | sha256sum -c -
        printf '%s  %s\n' "$hash" "$name" >>"$report"
    done < Profiles/Targets.txt
    for name in lean lake leanir leanchecker leanexport leanc everything; do
        test -x "$out/bin/$name"
    done
    echo 'PASS - all seven Linux programs linked from assembly.' >>"$report"
elif test -n "${1-}"; then
    echo 'Usage: sh Linux.sh [--full]' >&2
    exit 2
fi
grep '^PASS - ' "$report"
