#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
printf 'Output in %s\n' "$work"
cp Linux/lean "$work/lean"
chmod +x "$work/lean"
"$work/lean" --compile-u64-o Window.lean "$work/First.o"
"$work/lean" --compile-u64 Window.lean > "$work/Direct.s"
cmp "$work/First.o" Linux/Window.o
"$work/lean" --disassemble-u64-o "$work/First.o" > "$work/Window.s"
cmp "$work/Window.s" "$work/Direct.s"
cmp "$work/Window.s" Linux/Window.s
"$work/lean" --assemble-u64 "$work/Window.s" "$work/Second.o"
cmp "$work/First.o" "$work/Second.o"
"$work/lean" --link-u64-o "$work/Second.o" "$work/Window"
"$work/lean" --compile-u64-exe Window.lean "$work/Direct"
cmp "$work/Window" "$work/Direct"
cmp "$work/Window" Linux/Window
{
    read -r header
    while read -r x lo hi answer; do
        "$work/Window" "$x" "$lo" "$hi"
    done
} < Cases.tsv > "$work/Actual.txt"
cmp "$work/Actual.txt" Expected.txt
echo 'PASS - ELF object and image byte matches, 32 native interval checks.'
