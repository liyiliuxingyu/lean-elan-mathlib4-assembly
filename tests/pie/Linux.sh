#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./PIE-Linux-XXXXXX)
echo "Results in $out"
report="$out/Report.txt"
sha256sum -c Core.sha256 >"$out/Digests.log"
echo 'PASS - checked tools, sample inputs and scripts.' >"$report"
mkdir "$out/Linux"
assemble() {
    Linux/lean-assemble-scalar "$1" "$2.o"
    printf '%s  %s\n' "$3" "$2.o" | sha256sum -c -
    Linux/lean-object-scalar --image "$2.o" "$2.s"
    cmp "$1" "$2.s"
}
while read -r target unit hash
do
    [ "$target" = Linux ] || continue
    assemble "Sources/Linux/$unit.s" "$out/Linux/$unit" "$hash"
done < Sources/Objects.txt
while read -r target tool unit hash
do
    [ "$target" = Linux ] || continue
    Linux/lean-link-elf --expect "$hash" _start "$out/Linux/$tool" "$out/Linux/$unit.o" "$out/Linux/sha256.o"
    cmp "Linux/$tool" "$out/Linux/$tool"
done < Sources/Programs.txt
echo 'PASS - three objects, archive builder and PIE linker rebuilt from assembly.' >>"$report"
fixed="$out/Linux/lean-fixed"
linker="$out/Linux/lean-link-pie"
"$fixed" Sample/Linux "$out/Box"
while read -r unit hash
do
    assemble "Demo/$unit.s" "$out/$unit" "$hash"
done < Demo/Objects.txt
archive="$out/Box/libLeanAsm.a"
exe="$out/xor3"
bad="$out/Rejected"
"$linker" Demo/xor3.layout "$exe" "$out/Entry.o" "$out/Data.o" "$archive"
check_example() {
    echo "ee78e629e91746c22207b4ca0e4eba20f341fed4dc6ab631ba5db9cb3b1ab987  $exe" | sha256sum -c -
}
check_example
echo 'PASS - 11 relocations, all six kinds and the exact 3528-byte executable.' >>"$report"
reject() {
    if "$linker" "$@" >>"$out/Refusals.log" 2>&1; then exit 1; else test "$?" = 1; fi
    test ! -e "$bad"
}
cp "$out/Data.o" "$out/Changed.o"
echo X >>"$out/Changed.o"
reject Demo/xor3.layout "$bad" "$out/Data.o" "$out/Entry.o" "$archive"
reject Demo/xor3.layout "$bad" "$out/Entry.o" "$out/Changed.o" "$archive"
reject Demo/Info.json "$bad" "$out/Entry.o" "$out/Data.o" "$archive"
reject Demo/xor3.layout "$exe" "$out/Entry.o" "$out/Data.o" "$archive"
check_example
echo 'PASS - four expected failures and unchanged output.' >>"$report"
if test -x /lib/ld-musl-x86_64.so.1; then
    result=0
    "$exe" >"$out/Truth.txt" || result=$?
    test "$result" = 150
    printf 'Bool.xor3 8/8 mask=0x96\n' >"$out/Expected.txt"
    cmp "$out/Truth.txt" "$out/Expected.txt"
    echo 'PASS - executed Mathlib Bool.xor3 on all eight triples, mask 150.' >>"$report"
else
    echo 'SKIP - running xor3 requires the x86-64 musl loader.' >>"$report"
fi
if test "${1-}" = --full; then
    echo 'Checking the complete manifest and building all 12120 modules and 172 support objects'
    sha256sum -c SHA256SUMS.txt >"$out/Full.log"
    nat="$out/Native"
    sup="$out/Support"
    "$fixed" Modules "$nat"
    "$fixed" --images Runtime "$sup"
    mkdir "$out/bin"
    while read -r unit hash
    do
        assemble "Startup/$unit.s" "$out/$unit" "$hash"
    done < Startup/Objects.txt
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
cat "$report"
