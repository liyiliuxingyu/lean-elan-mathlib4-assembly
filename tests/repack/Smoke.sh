#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Execute the linked files on Linux with the specified, pinned musl sysroot.
set -eu
if test "$#" != 2; then
    echo "Usage: sh Smoke.sh RESULT-DIRECTORY MUSL-SYSROOT" >&2
    exit 2
fi
base=$(cd "$1" && pwd -P)
root=$(cd "$2" && pwd -P)
cd "$(dirname "$0")"
work=$(mktemp -d "$base/Smoke-XXXXXX")
echo "Smoke test in $work"
kit=$PWD
unset LD_PRELOAD LD_LIBRARY_PATH LEAN_SRC_PATH
(cd "$root" && sha256sum -c "$kit/Shared.sha256")
sha256sum -c Cases.sha256
mkdir "$work/lib"
while read -r so file
do
    cp "$root/usr/lib/$file" "$work/lib/$so"
done < Names.txt
while read -r group name unit h
do
    printf '%s  %s\n' "$h" "$base/bin/$name" | sha256sum -c -
done < Profiles/Targets.txt
cp -R Example/. "$work/"
cd "$work"
export HOME="$work" LEAN_PATH="$work" LEAN_SYSROOT="$work/Store" LEAN_NUM_THREADS=1
launch() {
    program=$1
    shift
    "$root/lib/ld-musl-x86_64.so.1" --library-path "$work/lib" "$base/bin/$program" "$@"
}
launch lean --version >Lean.txt
launch lake --version >Lake.txt
grep -F d633083e56e123dccdbeb6ca4e392fa47ad54e5a Lean.txt
grep -F 'Lake version' Lake.txt
read -r args < "$kit/Numbers.txt"
set -f
# Numbers.txt is an independently hashed list of decimal integers.
# shellcheck disable=SC2086
launch everything $args >Results.txt
cmp "$kit/Expected.txt" Results.txt
if launch everything invalid; then exit 1; else test "$?" = 2; fi
echo 'PASS - 264 Mathlib predictions. Invalid input rejected.' >Report.txt
launch lean -j1 -o Rebuilt.olean -c Rebuilt.c Rebuilt.lean
test -s Rebuilt.olean
cmp "$kit/Expected/Rebuilt.c" Rebuilt.c
if launch lean -j1 -o Wrong.olean -c Wrong.c Wrong.lean >Wrong.log 2>&1; then
    exit 1
else
    test "$?" = 1
fi
grep -F 'type mismatch' Wrong.log
test ! -e Wrong.olean
test ! -e Wrong.c
echo 'PASS - identical C output and rejected invalid proof.' >>Report.txt
cat Report.txt
