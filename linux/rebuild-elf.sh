#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Rebuild this known kit, offline, without make, binutils, Python or Lean.
set -eu
set -f
export LC_ALL=C
umask 022
other=
if [ "$#" = 1 ]; then
    other=$(CDPATH='' cd -- "$1" && pwd)
elif [ "$#" != 0 ]; then
    echo "Usage: sh Linux.sh [path-to-Windows-Second]" >&2
    exit 2
fi
CDPATH='' cd -- "$(dirname -- "$0")"
root=$(pwd)
out="$root/Build-Linux-$$"
mkdir "$out"
echo "Results in $out"
exec 3>"$out/Report.txt"
pass() { echo "$*"; echo "$*" >&3; }
trap 'rc=$?; if [ "$rc" -ne 0 ]; then echo "FAIL - status $rc. See $out" >&2; echo "FAIL - status $rc" >&3; fi' EXIT
sha256sum -c ELF.sha256 >"$out/Integrity.txt"
for tool in lean-object-scalar lean-assemble-scalar lean-link-elf
do
    if [ ! -x "Linux/$tool" ]; then
        echo "Restore execute permission with chmod +x Linux/* on an executable filesystem." >&2
        exit 2
    fi
done
pass 'PASS - ELF input manifest verified.'
round() (
    dest=$1
    seed=$2
    mkdir "$dest"
    cd "$dest"
    mkdir -p bin lean4/core-frontend lean4/frontend mathlib4 elan Aliases
    count=0
    while read -r hash obj
    do
        src=$root/Sources/ELF/${obj%.o}.s
        "$seed/lean-assemble-scalar" "$src" "$obj"
        "$seed/lean-object-scalar" --image "$obj" "${obj%.o}.s"
        cmp "$src" "${obj%.o}.s"
        count=$((count+1))
    done <"$root/Expected/Objects.txt"
    test "$count" = 177
    sha256sum -c "$root/Expected/Objects.txt" >Objects.log
    programs=0
    archives=0
    while read -r target hash entry inputs
    do
        # The manifest uses portable names. Globbing is disabled.
        set -- $inputs
        if [ "$entry" = "-" ]; then
            "$seed/lean-link-elf" --archive-expect "$hash" "$target" "$@"
            archives=$((archives+1))
        else
            "$seed/lean-link-elf" --expect "$hash" "$entry" "$target" "$@"
            programs=$((programs+1))
        fi
        printf '%s  %s\n' "$hash" "$target" | sha256sum -c -
    done <"$root/Expected/Links.txt"
    test "$archives" = 2 && test "$programs" = 38
    count=0
    while read -r alias
    do
        ln -s ../bin/elan "Aliases/$alias"
        cmp "Aliases/$alias" bin/elan
        count=$((count+1))
    done <"$root/Expected/Aliases.txt"
    test "$count" = 7
    for tool in lean-object-scalar lean-assemble-scalar lean-link-elf
    do
        cmp "bin/$tool" "$root/Linux/$tool"
    done
)
echo 'Rebuilding generation 1 from the three assembly tools'
round "$out/First" "$root/Linux" >"$out/First.log" 2>&1
pass 'PASS - first generation built from 177 assembly sources.'
echo 'Rebuilding generation 2 with generation 1'
round "$out/Second" "$out/First/bin" >"$out/Second.log" 2>&1
compare() {
    while read -r hash name
    do
        cmp "$1/$name" "$out/Second/$name"
    done <Expected/Objects.txt
    while read -r target rest
    do
        cmp "$1/$target" "$out/Second/$target"
    done <Expected/Links.txt
    while read -r alias
    do
        cmp "$1/Aliases/$alias" "$out/Second/Aliases/$alias"
    done <Expected/Aliases.txt
}
compare "$out/First"
pass 'PASS - 177 objects, 2 libraries, 38 programs and 7 Elan aliases identical.'
if [ -n "$other" ]; then
    compare "$other"
    pass 'PASS - Windows cross-build matches all 224 Linux files.'
fi
(
    cd "$out/Second"
    export HOME="$out/Home" ELAN_HOME="$out/LocalElan" LEAN_RECURSION_COUNT=0
    unset ELAN_TOOLCHAIN ELAN_DIST_ARCHIVE_DIR LEAN_PATH
    mkdir "$HOME"
    bin/elan toolchain link local-assembly "$out/Second"
    bin/elan run local-assembly lean "$root/Examples/Identity.lean"
    Aliases/lean +local-assembly "$root/Examples/Identity.lean"
    bin/lean-check "$root/Examples/Identity.lean"
    status=0
    bin/lean "$root/Examples/Invalid.lean" >Wrong.out 2>Wrong.err || status=$?
    test "$status" = 1 && test ! -s Wrong.out && test -s Wrong.err || exit 1
    bin/lean --compile-u64 "$root/Examples/BitPack.lean" >BitPack.s
    bin/lean-u64-compile "$root/Examples/BitPack.lean" >Direct.s
    cmp Direct.s BitPack.s
    bin/lean --compile-u64-exe "$root/Examples/BitPack.lean" BitPack
    test "$(./BitPack 4660 43981)" = 52532
    bin/lean-math-check
    bin/lean-runtime-check
    bin/selftest
    status=0
    bin/lean-link-elf --entry _start bin/lean lean4/link-elf.o lean4/pack-sha256.o 2>Exists.err || status=$?
    test "$status" = 2 && test -s Exists.err || exit 1
    cmp bin/lean "$out/First/bin/lean"
    status=0
    bin/lean-link-elf --entry _start invalid-output lean4/link-elf.o 2>Missing.err || status=$?
    test "$status" = 2 && test -s Missing.err && test ! -e invalid-output || exit 1
) >"$out/Smoke.log" 2>&1
cat "$out/Smoke.log"
pass 'PASS - local Elan proxy, theorem checks, BitPack(4660,43981) = 52532, math and runtime tests.'
pass 'PASS - existing output preserved and unresolved symbol refused.'
