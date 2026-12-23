#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
prefix=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
cd "$prefix"
inputs=$prefix/examples
unset LEAN_PATH LEAN_SRC_PATH LEAN_SYSROOT LEAN_GITHASH LEAN_CC ELAN_HOME
export PATH="$prefix/bin:$PATH" LEAN_NUM_THREADS=1
case "$*" in
    '') ;;
    --verify)
        sha256sum -c SHA256SUMS.txt >/dev/null
        echo 'PASS: full file inventory'
        ;;
    *) echo 'Usage: sh Test-All.sh [--verify]' >&2; exit 2 ;;
esac
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
sh "$inputs/linux_smoke.sh" "$prefix" "$inputs"
cp "$inputs/Solver.lean" "$work/"
(cd "$work" && "$prefix/bin/lean" -j1 --run Solver.lean >solver.txt)
test "$(cat "$work/solver.txt")" = "UNSAT SAT SAT UNSAT"
echo 'PASS: incremental SAT solver'
mkdir "$work/sdk" "$work/math"
(cd "$work/sdk" && sh "$inputs/linux_sdk.sh" "$prefix" "$inputs")
(cd "$work/math" && sh "$inputs/linux_mathlib.sh" "$prefix" "$inputs")
if command -v gcc >/dev/null 2>&1 && command -v objdump >/dev/null 2>&1 && [ -r /usr/include/stdio.h ]; then
    cd "$work/math"
    LEAN_CC=gcc "$prefix/bin/leanc" -O2 -S -masm=intel Everything.c -o code.s
    gcc -c code.s -o code.o
    # Both GCC paths need the same dialect. The assembler can assign
    # different local symbol ordinals to the AT&T form of the same input.
    LEAN_CC=gcc "$prefix/bin/leanc" -O2 -masm=intel -c Everything.c -o direct.o
    cmp code.o direct.o
    objdump -dr -Mintel code.o >code.disasm.txt
    grep -q 'initialize_Everything' code.disasm.txt
    echo 'PASS: leanc with GCC, ELF reassembly, direct object and relocation listing'
else
    echo 'SKIP: optional C compiler test requires GCC, musl headers and binutils'
fi
echo 'PASS: LeanAsm Linux x86-64'
