#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Check-XXXXXXXX)
echo "Results in $out"
(
    sha256sum -c SHA256SUMS.txt >"$out/Hashes.txt"
    echo "PASS - all release files match."
    for fmt in Windows Linux; do
        ./Linux/lean-fieldview build "$fmt/Review.field64" "$out/$fmt.o"
        cmp "$fmt/Review.o" "$out/$fmt.o"
    done
    echo "PASS - both COFF and ELF objects reproduced."
    exe=./Linux/lean-proof-scan
    "$exe" <Review.bin >"$out/Counts.txt"
    cmp Example/Expected.txt "$out/Counts.txt"
    for id in 0 1 10 386682 585803; do
        "$exe" "$id" <Review.bin >"$out/Row$id.txt"
        cmp "Example/Row$id.txt" "$out/Row$id.txt"
    done
    rc=0
    "$exe" 0 <Example/Damaged.bin >"$out/Bad.txt" 2>"$out/Error.txt" || rc=$?
    test "$rc" -eq 4 && test ! -s "$out/Bad.txt" || exit 1
    cat "$out/Counts.txt"
    echo "PASS - all totals, five examples and a damaged report."
    unset LEAN_PATH
    for mode in Strict Direct; do
        case "$mode" in Strict) flag=--explain ;; Direct) flag=--with-propext ;; esac
        rc=0
        ./Linux/lean-v5-depth "$flag" --packed-library <Example/Examples.bin >"$out/$mode.tsv" 2>"$out/$mode.err" || rc=$?
        test "$rc" -eq 1 && test ! -s "$out/$mode.err" || exit 1
        cmp "$out/$mode.tsv" "Example/$mode.tsv"
    done
    echo "PASS - 12 unconditional, 2 requiring propext and 42 unsupported in the sample."
) >"$out/Report.txt"
cat "$out/Report.txt"
