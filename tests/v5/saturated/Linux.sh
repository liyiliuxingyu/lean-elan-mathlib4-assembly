#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
export LC_ALL=C
umask 077
out=$(mktemp -d ./Check-Linux-XXXXXX)
echo "Results in $out"
sha256sum -c SHA256SUMS.txt >"$out/Inputs.txt"
mkdir "$out/COFF" "$out/ELF"
view=./Linux/lean-fieldview
check=$out/lean-v5-depth
export LEAN_PATH=$PWD/Examples
@ELF@
./Linux/lean-link-elf --archive-expect @ARCHIVE@ "$out/Runtime.a" @MEMBERS@
./Linux/lean-link-elf --expect @ELF-SHA@ _start "$check" @DIRECT@ "$out/Runtime.a"
echo "PASS - rebuilt and verified the static Linux checker." > "$out/Report.txt"
@COFF@
./Linux/lean-gui-link --expect @PE@ win_start "$out/lean-v5-depth.exe" @WIN-OBJECTS@
echo "PASS - rebuilt and verified the Windows checker without running PE." >> "$out/Report.txt"
expected_exit() {
    expect=$1
    shift
    rc=0
    "$@" || rc=$?
    test "$rc" -eq "$expect"
}
expected_exit 1 ./Linux/lean-v5-defaults --explain Examples/Depth.olean --all --lean-path >"$out/Old.tsv"
cmp Examples/Old.tsv "$out/Old.tsv"
expected_exit 1 "$check" --explain Examples/Depth.olean --all --lean-path >"$out/New.tsv"
cmp Examples/New.tsv "$out/New.tsv"
echo "PASS - 28 checked, eight limits, no rejected original proofs." >>"$out/Report.txt"
expected_exit 1 "$check" --explain --library --lean-path <Examples/Root.nul >"$out/Mapped.tsv"
"$check" --pack-library --lean-path <Examples/Root.nul >"$out/Module.bin"
LEAN_PATH="" expected_exit 1 "$check" --explain --packed-library <"$out/Module.bin" >"$out/Packed.tsv"
cmp Examples/Mapped.tsv "$out/Mapped.tsv"
cmp "$out/Mapped.tsv" "$out/Packed.tsv"
echo "PASS - packed and mapped inputs agree." >>"$out/Report.txt"
export LEAN_PATH="$PWD/Examples"
for name in bind77 bind78 bind207 proof150 share7; do
    "$check" --explain Examples/Depth.olean Depth.$name --lean-path
done
expected_exit 1 "$check" --explain Examples/Depth.olean Depth.bind208 --lean-path >"$out/LimitType.tsv" 2>"$out/LimitType.txt"
cmp Examples/LimitType.tsv "$out/LimitType.tsv"
cmp Examples/Limit.txt "$out/LimitType.txt"
expected_exit 1 "$check" --explain Examples/Depth.olean Depth.proof212 --lean-path >"$out/Limit.tsv" 2>"$out/Limit.txt"
cmp Examples/Limit.tsv "$out/Limit.tsv"
cmp Examples/Limit.txt "$out/Limit.txt"
echo "PASS - named results distinguish proof limits and type limits." >>"$out/Report.txt"
./Linux/depth-edges
echo "PASS - 67 depth walk checks." >>"$out/Report.txt"
expected_exit 1 "$check" --explain Signature/Depth.olean --all --lean-path >"$out/Signature.tsv"
cmp Signature/Expected.tsv "$out/Signature.tsv"
echo "PASS - the substituted proof was rejected." >>"$out/Report.txt"
expected_exit 1 "$check" --explain Invalid/Depth.olean --all --lean-path >"$out/Invalid.tsv"
cmp Invalid/Expected.tsv "$out/Invalid.tsv"
echo "PASS - three proof errors detected in the shared body." >>"$out/Report.txt"
expected_exit 1 "$check" --explain Examples/ExtProof.olean --all --lean-path >"$out/Strict.tsv"
cmp Examples/Strict.tsv "$out/Strict.tsv"
expected_exit 1 "$check" --with-propext Examples/ExtProof.olean --all --lean-path >"$out/Conditional.tsv"
cmp Examples/Conditional.tsv "$out/Conditional.tsv"
echo "PASS - three strict, six conditional and three unsupported." >> "$out/Report.txt"
expected_exit 4 "$check" --with-propext Examples/ExtProof.olean ExtProof.same --lean-path 2>"$out/Notice.txt"
cmp Examples/Notice.txt "$out/Notice.txt"
echo "PASS - conditional result kept separate with exit code 4." >> "$out/Report.txt"
cat "$out/Report.txt"
