#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Condition-XXXXXXXX)
echo "Results in $out"
sha256sum -c SHA256SUMS.txt > "$out/Verified.txt"
check() {
    printf '%s  %s\n' "$2" "$1" | sha256sum -c -
}
build() {
    Linux/lean-fields build "Linux/$1.s" "$out/$1.o"
    check "$out/$1.o" "$2"
    Linux/lean-fields check "$out/$1.o" "Linux/$1.s"
    Linux/lean-slice "$out/$1.o" lp_mathlib_Bool_xor3 "$out/$1.inc" 00000040
    cat Linux/Prefix.inc "$out/$1.inc" Linux/Suffix.inc > "$out/${1}Unit.s"
    Linux/lean-fields build "$out/${1}Unit.s" "$out/${1}Unit.o"
    check "$out/${1}Unit.o" "$3"
    Linux/lean-link-elf --expect "$4" _start "$out/$1" "$out/Main.o" "$out/${1}Unit.o"
    check "$out/$1" "$4"
}
Linux/lean-fields build Linux/Main.s "$out/Main.o"
check "$out/Main.o" d9a24b1d8cd0c04ab434cd9dacb599e89b4e4bafeecb5cff555843e39735ffab
build Basic 43a054aa97f1e3e694d40bb3df1cf057a7dffadd214ee3b04ebc420c9e8dd850 46372b64c19cb15cc2c429b9162dcfc161b11e31475f909f4080331214a24d3e 194486db1689d7f72c7f81e10669a26d085801ad135c3ac4e61126ea9cbeb531
build Modified 46145033d6c6c0ec01f48d7adacd078db83a0eda4fec6ba566921ee440fec865 173fc41126cb6da2ec9cb15e41ef4528817ad92a969b7cc9113b05a6a064e7a5 83bb6278856aa179eb0ec4e57bf127e2a2412ae29831361c08decd18a2c6d65b
status=0
"$out/Basic" || status=$?
test "$status" = 150
echo 'PASS - CMOVE returned 150 for all eight inputs.' > "$out/Report.txt"
status=0
"$out/Modified" || status=$?
test "$status" = 40
echo 'PASS - CMOVNE returned 40 for all eight inputs.' >> "$out/Report.txt"
echo 'PASS - complete modules, extracted units, caller and programs matched.' >> "$out/Report.txt"
cat "$out/Report.txt"
