#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Test-Linux-XXXXXX)
echo "Results in $out"
sha256sum -c Core.sha256 >"$out/Digests.log"
mkdir "$out/Linux"
while read -r target name hash
do
    [ "$target" = Linux ] || continue
    Linux/lean-assemble-scalar "Sources/Linux/$name.s" "$out/Linux/$name.o"
    printf '%s  %s\n' "$hash" "$out/Linux/$name.o" | sha256sum -c -
    Linux/lean-object-scalar --image "$out/Linux/$name.o" "$out/Linux/$name.s"
    cmp "Sources/Linux/$name.s" "$out/Linux/$name.s"
done < Sources/Objects.txt
hash=$(sed -n 's/^Linux //p' Sources/Programs.txt)
tool=$out/Linux/lean-fixed
Linux/lean-link-elf --expect "$hash" _start "$tool" "$out/Linux/fixed.o" "$out/Linux/sha256.o"
cmp Linux/lean-fixed "$tool"
echo 'PASS - Linux packer regenerated from assembly.' >"$out/Report.txt"
reject() {
    if "$tool" "$@" >>"$out/Negative.log" 2>&1; then exit 1; else test "$?" = 1; fi
}
for k in Windows Linux
do
    mkdir -p "$out/$k"
    native="$out/$k/Native"
    images="$out/$k/Images"
    "$tool" --check "Sample/$k"
    "$tool" "Sample/$k" "$native"
    "$tool" --export "$native" "$images"
    "$tool" --check "$images"
    reject --export "$native" "$images"
    reject "$images" "$native"
    reject "$native" "$out/Rejected"
    test ! -e "$out/Rejected"
    while read -r file
    do
        cmp "Sample/$k/$file" "$images/$file"
    done < "Sample/$k.txt"
    echo "PASS - $k 9 members, 5 drivers, all sources and 3 refusals." >>"$out/Report.txt"
done
cat "$out/Report.txt"
