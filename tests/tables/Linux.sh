#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
test "$#" = 0 || exit 2
cd "$(dirname "$0")"
out=$(mktemp -d ./Tables-Linux-XXXXXX)
echo "Results in $out"
app=Tools/Linux/lean-table
read -r target files count < Target.txt
report="$out/Report.txt"
echo "$target target, $files source files, $count examples" >"$report"
digest() {
    printf '%s  %s\n' "$2" "$1" | sha256sum -c -
}
n=0
while read -r src obj text key
do
    digest "$src" "$text"
    "$app" build "$src" "$out/$key.o"
    digest "$out/$key.o" "$obj"
    "$app" check "$out/$key.o" "$src"
    "$app" dump "$out/$key.o" "$out/$key.s"
    cmp "$out/$key.s" "$src"
    echo "$obj  $src -- $key.o" >>"$report"
    n=$((n+1))
done < Examples.txt
test "$n" = "$count"
echo 'PASS - all examples matched the original objects and source files.' >>"$report"
reject() {
    if "$app" "$@" >>"$out/Refused.txt" 2>&1; then exit 1; else test "$?" = 1; fi
}
reject build Modules/07355.s "$out/Case00.o"
while read -r src obj text key
do
    digest "$out/$key.o" "$obj"
done < Examples.txt
reject check "$out/Case00.o" "$out/Case01.s"
echo 'PASS - occupied path and different object refused.' >>"$report"
cat "$report"
