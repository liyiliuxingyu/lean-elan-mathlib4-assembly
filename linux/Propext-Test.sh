#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
export LEAN_PATH="$PWD/Examples"
tool=Linux/lean-v5-check
root=Examples/ExtProof.olean
out=$(mktemp -d ./Proof-XXXXXXXX)
log=$out/Report.txt
echo "Log in $log"
echo "LeanAsm 138 / offline proof check" >"$log"

expect() {
    code=$1
    shift
    rc=0
    "$tool" "$@" || rc=$?
    if [ "$rc" != "$code" ]; then
        echo "Unexpected status $rc for $*" >&2
        exit 1
    fi
}
check_set() {
    expect 1 "$1" "$root" --all --lean-path >"$out/$2.tsv" 2>>"$log"
    cmp "$out/$2.tsv" "Examples/$2.tsv"
    cat "$out/$2.tsv" >>"$log"
}
named() {
    expect "$3" "$1" "$root" "$2" --lean-path >"$out/$4.txt" 2>"$out/$4.err"
    echo "$1 $2 exit $3" >>"$log"
}
check_set --explain Strict
check_set --with-propext Conditional
named --explain ExtProof.refl 0 StrictRefl
named --explain ExtProof.same 1 StrictSame
named --with-propext ExtProof.refl 0 ConditionalRefl
named --with-propext ExtProof.same 4 ConditionalSame
named --with-propext ExtProof.mixed 1 OtherAxiom
named --with-propext ExtProof.Pretend.shadow 1 Shadow
cmp "$out/ConditionalSame.err" Expected/Notice.txt
for f in StrictSame OtherAxiom Shadow
do
    cmp "$out/$f.txt" "Expected/$f.txt"
done
expect 0 --pack-library --lean-path <Expected/Modules.nul >"$out/Closure.bin" 2>>"$log"
export LEAN_PATH=""
expect 1 --with-propext --packed-library <"$out/Closure.bin" >"$out/Stream.tsv" 2>>"$log"
cmp "$out/Stream.tsv" Expected/Stream.tsv
export LEAN_PATH="$PWD/Examples"
expect 0 --with-propext Proof-Code/Plain/ExtProof.olean ExtProof.same --lean-path >"$out/Plain.txt" 2>>"$log"
cmp Proof-Code/With/ExtProof.c Proof-Code/Plain/ExtProof.c
cmp Proof-Code/With/ExtProof.olean Proof-Code/Plain/ExtProof.olean
rc=0
cmp Proof-Code/With/ExtProof.olean.private Proof-Code/Plain/ExtProof.olean.private >>"$log" || rc=$?
test "$rc" = 1
for platform in Linux Windows
do
    object=Proof-Code/With/$platform/Direct.o
    cmp "$object" "Proof-Code/Plain/$platform/Direct.o"
    cmp "$object" "Proof-Code/With/$platform/Clang.o"
    cmp "$object" "Proof-Code/Plain/$platform/Clang.o"
done
Linux/lean-object Proof-Code/With/Linux/Direct.o "$out/Linux.s" >>"$log" 2>&1
Linux/lean-assemble "$out/Linux.s" "$out/Linux.o" >>"$log" 2>&1
cmp "$out/Linux.s" Proof-Code/With/Linux/Code.s
cmp "$out/Linux.o" Proof-Code/With/Linux/Direct.o
Linux/lean-object --image Proof-Code/With/Windows/Direct.o "$out/Windows.s" >>"$log" 2>&1
Linux/lean-assemble "$out/Windows.s" "$out/Windows.o" >>"$log" 2>&1
cmp "$out/Windows.o" Proof-Code/With/Windows/Direct.o
echo "PASS - altered private proof, same C and matching COFF and ELF objects." | tee -a "$log"
cat "$out/Conditional.tsv"
echo "PASS - 3 strict, 6 conditional on propext, 3 unsupported." | tee -a "$log"
echo "PASS - direct and packed, 6 named queries, shadow and unrelated axiom refused." | tee -a "$log"
