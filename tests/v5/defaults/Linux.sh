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
check=$out/lean-v5-defaults
export LEAN_PATH=$PWD/Examples
@ELF@
./Linux/lean-link-elf --archive-expect @ARCHIVE@ "$out/Runtime.a" @MEMBERS@
./Linux/lean-link-elf --expect @ELF-SHA@ _start "$check" @DIRECT@ "$out/Runtime.a"
echo "PASS - rebuilt and verified the static Linux checker." > "$out/Report.txt"
@COFF@
./Linux/lean-gui-link --expect @PE@ win_start "$out/lean-v5-defaults.exe" @WIN-OBJECTS@
echo "PASS - rebuilt and verified the Windows checker without running PE." >> "$out/Report.txt"
expected_exit() {
    expect=$1
    shift
    rc=0
    "$@" || rc=$?
    test "$rc" -eq "$expect"
}
expected_exit 1 ./Linux/lean-v5-rules --explain Examples/Default.olean --all --lean-path >"$out/Old.tsv"
cmp Examples/Old.tsv "$out/Old.tsv"
"$check" --explain Examples/Default.olean --all --lean-path >"$out/New.tsv"
cmp Examples/New.tsv "$out/New.tsv"
"$check" --explain Examples/Default.olean Default.remember --lean-path
echo "PASS - strict checks increased from two to 21 using pinned Prelude data." >> "$out/Report.txt"
"$check" --explain --library --lean-path <Examples/Root.nul >"$out/Mapped.tsv"
"$check" --pack-library --lean-path <Examples/Root.nul >"$out/Module.bin"
LEAN_PATH="" "$check" --explain --packed-library <"$out/Module.bin" >"$out/Packed.tsv"
cmp "$out/Mapped.tsv" "$out/Packed.tsv"
cmp Examples/Mapped.tsv "$out/Mapped.tsv"
echo "PASS - packed and mapped inputs agree." >> "$out/Report.txt"
mkdir -p "$out/Domain/Init"
cp "Domain/Init/Tactics.olean" "$out/Domain/Init/Tactics.olean"
cp "Domain/Init/Tactics.olean.server" "$out/Domain/Init/Tactics.olean.server"
cp "Domain/Init/Tactics.olean.private" "$out/Domain/Init/Tactics.olean.private"
cp "Examples/Init/Prelude.olean" "$out/Domain/Init/Prelude.olean"
cp "Examples/Init/Prelude.olean.server" "$out/Domain/Init/Prelude.olean.server"
cp "Examples/Init/Prelude.olean.private" "$out/Domain/Init/Prelude.olean.private"
cp "Examples/Init/Coe.olean" "$out/Domain/Init/Coe.olean"
cp "Examples/Init/Coe.olean.server" "$out/Domain/Init/Coe.olean.server"
cp "Examples/Init/Coe.olean.private" "$out/Domain/Init/Coe.olean.private"
cp "Examples/Init/Notation.olean" "$out/Domain/Init/Notation.olean"
cp "Examples/Init/Notation.olean.server" "$out/Domain/Init/Notation.olean.server"
cp "Examples/Init/Notation.olean.private" "$out/Domain/Init/Notation.olean.private"
export LEAN_PATH="$PWD/$out/Domain"
expected_exit 1 "$check" --explain Examples/Default.olean --all --lean-path >"$out/Domain.tsv"
cmp Domain/Expected.tsv "$out/Domain.tsv"
echo "PASS - only two independent results survive a changed annotation." >> "$out/Report.txt"
export LEAN_PATH="$PWD/Examples"
expected_exit 1 "$check" --explain Data/Default.olean --all --lean-path >"$out/Data.tsv"
cmp Data/Expected.tsv "$out/Data.tsv"
echo "PASS - three uses of the malformed syntax were not accepted." >> "$out/Report.txt"
export LEAN_PATH="$PWD/Examples"
expected_exit 1 "$check" --explain Universe/Default.olean --all --lean-path >"$out/Universe.tsv"
cmp Universe/Expected.tsv "$out/Universe.tsv"
echo "PASS - wrong argument universe rejected by the kernel." >> "$out/Report.txt"
export LEAN_PATH="$PWD/Examples"
expected_exit 1 "$check" --explain Invalid/Default.olean --all --lean-path >"$out/Invalid.tsv"
cmp Invalid/Expected.tsv "$out/Invalid.tsv"
echo "PASS - incorrect proof rejected by the kernel." >> "$out/Report.txt"
expected_exit 1 "$check" --explain Examples/ExtProof.olean --all --lean-path >"$out/Strict.tsv"
cmp Examples/Strict.tsv "$out/Strict.tsv"
expected_exit 1 "$check" --with-propext Examples/ExtProof.olean --all --lean-path >"$out/Conditional.tsv"
cmp Examples/Conditional.tsv "$out/Conditional.tsv"
echo "PASS - three strict, six conditional and three unsupported." >> "$out/Report.txt"
expected_exit 4 "$check" --with-propext Examples/ExtProof.olean ExtProof.same --lean-path 2>"$out/Notice.txt"
cmp Examples/Notice.txt "$out/Notice.txt"
echo "PASS - conditional result kept separate with exit code 4." >> "$out/Report.txt"
cat "$out/Report.txt"
