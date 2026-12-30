#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Full-Linux-XXXXXX)
echo "Results in $out"
sha256sum -c SHA256SUMS.txt >"$out/Digests.log"
Linux/lean-fixed Modules "$out/Native"
Linux/lean-fixed --images Runtime "$out/Support"
Linux/lean-fixed --export "$out/Native" "$out/Images"
for k in NATIVE.json ASSEMBLY.json MODULES.tsv
do
    cmp "Modules/$k" "$out/Images/$k"
done
echo 'PASS - complete module archive, runtime and re-exported Linux sources.' >"$out/Report.txt"
cat "$out/Report.txt"
