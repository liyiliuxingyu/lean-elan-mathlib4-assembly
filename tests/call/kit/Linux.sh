#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
export LC_ALL=C
umask 077
out=$(mktemp -d ./Check-Linux-XXXXXX)
echo "Results in $out"
sha256sum -c SHA256SUMS.txt >"$out/Hashes.txt"
echo "PASS - tool, catalog and input hashes." >"$out/Report.txt"
tool="$out/lean-c-call"
Linux/lean-fieldview build Linux/Call.field64 "$out/Linux.o"
Linux/lean-link-elf --expect @Linux/lean-c-call@ _start "$tool" "$out/Linux.o"
cmp Linux/lean-c-call "$tool"
echo "PASS - rebuilt Linux compiler." >>"$out/Report.txt"
Linux/lean-fieldview build Windows/Call.field64 "$out/Win.o"
Linux/lean-gui-link --expect @Windows/lean-c-call.exe@ win_start "$out/lean-c-call.exe" "$out/Win.o"
cmp Windows/lean-c-call.exe "$out/lean-c-call.exe"
echo "PASS - rebuilt the Windows compiler without running PE." >>"$out/Report.txt"
"$tool" --pick 472 C/C0223.batch "$out/Input.c"
cmp Example/Input.c "$out/Input.c"
for t in coff elf; do
    "$tool" "--$t" "$out/Input.c" "$out/$t.o"
    "$tool" --recover "$out/$t.o" "$out/$t.s"
    cmp "Example/$t.s" "$out/$t.s"
    "$tool" --assemble "$out/$t.s" "$out/$t-again.o"
    cmp "$out/$t.o" "$out/$t-again.o"
done
echo "PASS - one call and five releases, two calling conventions." >>"$out/Report.txt"
rc=0
"$tool" --coff Example/Invalid.c "$out/Wrong.o" 2>"$out/Invalid.txt" || rc=$?
test "$rc" = 4 && test ! -e "$out/Wrong.o" || exit 1
rc=0
"$tool" --pick 0 C/C0223.batch "$out/Input.c" 2>"$out/Exists.txt" || rc=$?
test "$rc" = 3
cmp Example/Input.c "$out/Input.c"
echo "PASS - malformed input rejected and prior output unchanged." >>"$out/Report.txt"
Linux/Direct >"$out/Direct.txt"
cmp Example/Success.txt "$out/Direct.txt"
Linux/Assembled >"$out/Assembled.txt"
cmp Example/Success.txt "$out/Assembled.txt"
echo "PASS - 16058 chains, 64232 return and reference-count checks per build." >>"$out/Report.txt"
for t in coff elf; do
    n=0
    while read -r id src obj1 asm1 obj2 asm2; do
        n=$((n+1))
        file="C/C$id.batch"
        base="$out/$t$id"
        if test "$t" = coff; then
            obj=$obj1
            asm=$asm1
        else
            obj=$obj2
            asm=$asm2
        fi
        "$tool" "--batch-$t" "$file" "$base.obj"
        "$tool" --batch-recover "$base.obj" "$base.asm"
        printf '%s  %s\n' "$obj" "$base.obj" "$asm" "$base.asm" | sha256sum -c - >>"$out/Hashes.txt"
        "$tool" --batch-assemble "$base.asm" "$base.back"
        cmp "$base.obj" "$base.back"
        "$tool" "--batch-asm-$t" "$file" "$base.direct"
        cmp "$base.asm" "$base.direct"
    done <Batches.txt
    test "$n" = 390
    echo "PASS - 199504 $t objects and assembly listings." >>"$out/Report.txt"
done
cat "$out/Report.txt"
