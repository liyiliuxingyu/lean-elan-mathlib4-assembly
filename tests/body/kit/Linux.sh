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
tool="$out/lean-c-body"
Linux/lean-fieldview build Linux/Body.field64 "$out/Linux.o"
Linux/lean-link-elf --expect @Linux/lean-c-body@ _start "$tool" "$out/Linux.o"
cmp Linux/lean-c-body "$tool"
echo "PASS - rebuilt Linux compiler." >>"$out/Report.txt"
Linux/lean-fieldview build Windows/Body.field64 "$out/Win.o"
Linux/lean-gui-link --expect @Windows/lean-c-body.exe@ win_start "$out/lean-c-body.exe" "$out/Win.o"
cmp Windows/lean-c-body.exe "$out/lean-c-body.exe"
echo "PASS - rebuilt the Windows compiler without running PE." >>"$out/Report.txt"
"$tool" --pick 183 C/C031.bin "$out/Input.c"
cmp Example/Input.c "$out/Input.c"
for t in coff elf; do
    "$tool" "--$t" "$out/Input.c" "$out/$t.o"
    "$tool" --recover "$out/$t.o" "$out/$t.s"
    cmp "Example/$t.s" "$out/$t.s"
    "$tool" --assemble "$out/$t.s" "$out/$t-again.o"
    cmp "$out/$t.o" "$out/$t-again.o"
    Linux/lean-fieldview dump "$out/$t.o" "$out/$t.field64"
    Linux/lean-fieldview build "$out/$t.field64" "$out/$t-fields.o"
    cmp "$out/$t.o" "$out/$t-fields.o"
    Linux/lean-fieldview list "$out/$t.o" "$out/$t.txt"
    for ext in o txt field64; do cmp "Example/$t.$ext" "$out/$t.$ext"; done
done
echo "PASS - closures and constructors, two calling conventions." >>"$out/Report.txt"
rc=0
"$tool" --coff Example/Invalid.c "$out/Wrong.o" 2>"$out/Invalid.txt" || rc=$?
test "$rc" = 4 && test ! -e "$out/Wrong.o" || exit 1
rc=0
"$tool" --pick 0 C/C031.bin "$out/Input.c" 2>"$out/Exists.txt" || rc=$?
test "$rc" = 3
cmp Example/Input.c "$out/Input.c"
echo "PASS - malformed input rejected and prior output unchanged." >>"$out/Report.txt"
for id in 069 070 071 072; do
    for k in Direct Recovered; do
        "Linux/$k$id" >"$out/$k$id.txt"
        cmp "Example/Success$id.txt" "$out/$k$id.txt"
    done
done
echo "PASS - 5910 trials and 40092 field checks per build, two builds agree." >>"$out/Report.txt"
for t in coff elf; do
    n=0
    while read -r id src obj1 asm1 obj2 asm2; do
        n=$((n+1))
        file="C/C$id.bin"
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
    test "$n" = 70
    echo "PASS - 35356 $t objects and assembly listings." >>"$out/Report.txt"
done
cat "$out/Report.txt"
