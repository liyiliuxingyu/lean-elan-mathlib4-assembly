#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Inputs: directory with the seven ELF programs, matching Lean library and headers.
# The caller supplies the x86-64 musl environment and a C compiler.
set -eu
if [ "$#" != 3 ]; then
    echo 'Usage: sh tests/pie/sdk.sh BIN LEAN_SYSROOT NEW-OUTPUT' >&2
    exit 2
fi
bin=$(cd "$1" && pwd)
sysroot=$(cd "$2" && pwd)
repo=$(cd "$(dirname "$0")/../.." && pwd)
test -f "$sysroot/include/lean/lean.h"
test -f "$sysroot/lib/lean/Init.olean"
mkdir "$3"
cd "$3"
export PATH="$bin:$PATH"
export LEAN_SYSROOT="$sysroot" LEAN_PATH="$PWD:$sysroot/lib/lean" LEAN_NUM_THREADS=1
: "${LEAN_CC:=gcc}"
export LEAN_CC
unset LEAN_SRC_PATH
"$bin/lean" --version >Version.txt
grep 'd633083e56e123dccdbeb6ca4e392fa47ad54e5a' Version.txt
"$bin/lake" --version >Lake.txt
grep 'Lake version' Lake.txt
"$bin/leanc" --print-cflags
"$bin/leanc" --print-ldflags
cp "$repo/examples/Rebuilt.lean" "$repo/tests/export/Identity.lean" .
"$bin/lean" -j1 -o Rebuilt.olean -c Rebuilt.c Rebuilt.lean
echo '5a8d7887ceaae7b8d71cc0095ce9ce2d50433ace9a526208cbbee8f471bb9791  Rebuilt.c' | sha256sum -c -
"$bin/leanc" -c Rebuilt.c -o Direct.o
"$bin/leanc" -S Rebuilt.c -o Compiler.s
as --64 Compiler.s -o ViaText.o
cmp Direct.o ViaText.o
sha256sum Direct.o ViaText.o
sed 's/Nat.le_trans a b/Nat.le_trans b a/' Rebuilt.lean >Wrong.lean
if "$bin/lean" -j1 -o Wrong.olean -c Wrong.c Wrong.lean >Wrong.txt 2>&1; then
    exit 1
else
    test "$?" = 1
fi
grep 'type mismatch' Wrong.txt
test ! -e Wrong.olean
test ! -e Wrong.c
"$bin/lean" -j1 -o Identity.olean -c Identity.c Identity.lean
"$bin/leanexport" Identity -- check_id >Identity.jsonl
"$bin/leanchecker" --from-export Identity.jsonl >Identity.txt
grep 'accepts the solution' Identity.txt
"$bin/leanexport" Init -- Nat.add_comm >Addition.jsonl
"$bin/leanchecker" --from-export Addition.jsonl >Addition.txt
grep 'accepts the solution' Addition.txt
echo '{"name":"Init.Data.UInt.Basic","isModule":true,"importArts":{},"plugins":[],"dynlibs":[],"options":{}}' >setup.json
"$bin/leanir" setup.json Test.ir Test.c
test -s Test.ir
grep -q Init_Data_UInt_Basic Test.c
sha256sum Identity.c Test.ir Test.c
python3 -B - "$bin/everything" <<'PY'
import subprocess
import sys

inputs = [*range(256), 256, 257, 354, 65535, 2**32, 2**64-1, 2**64, 2**127+65]
answers = []
for n in inputs:
    x = n % (2**64)
    c = x % 256
    letter = 65 <= c <= 90 or 97 <= c <= 122
    digit = 48 <= c <= 57
    even = x % 2 == 0
    row = [x, c, letter, digit, even and letter, even ^ (letter or digit) ^ digit]
    answers.append(" ".join(map(str, row)).lower())
actual = subprocess.check_output([sys.argv[1], *map(str, inputs)])
if actual != ("\n".join(answers) + "\n").encode():
    sys.exit("Mathlib output differs")
if subprocess.run([sys.argv[1], "invalid"]).returncode != 2:
    sys.exit("unexpected exit status for invalid input")
print("PASS - 264 Mathlib predictions and expected refusal")
PY
echo 'PASS - all seven programs, Lean and C, two proofs replayed and IR generated'
