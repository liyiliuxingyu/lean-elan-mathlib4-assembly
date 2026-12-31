#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./From-C-Linux-XXXXXX)
echo "Results in $out"
gcc --version >"$out/Report.txt"
as --version >>"$out/Report.txt"
for name in Basic Rebuilt
do
    for f in 0 1 2 s
    do
        key="$name$f"
        dir="$out/$key"
        ref="Objects/Linux/$key"
        echo "Building $key" >>"$out/Report.txt"
        mkdir "$dir"
        gcc -Iinclude -O"$f" -c "$name.c" -o "$dir/Direct.o"
        gcc -Iinclude -O"$f" -S "$name.c" -o "$dir/Compiler.s"
        as --64 "$dir/Compiler.s" -o "$dir/ViaText.o"
        cmp "$dir/Direct.o" "$dir/ViaText.o"
        cmp "$dir/Direct.o" "$ref/Direct.o"
        cmp "$dir/Compiler.s" "$ref/Compiler.s"
    done
done
echo 'PASS - eight pairs of GCC objects and eight exact assembly listings.' >>"$out/Report.txt"
cat "$out/Report.txt"
