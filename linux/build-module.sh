#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Build the standalone ZIP module reader without a C runtime.
set -eu
cd "$(dirname "$0")/.."
out="${1:-build/linux-module}"
mkdir -p "$out"
if [ -e "$out/lean-module" ]; then
    echo "Choose an empty output directory." >&2
    exit 1
fi
tmp=$(mktemp -d "$out/.build.XXXXXX")
trap 'rm -f "$tmp/cli.o" "$tmp/inflate.o" "$tmp/sha256.o" "$tmp/lean-module"; rmdir "$tmp"' EXIT
as --64 -I . -o "$tmp/cli.o" linux/lean-module.s
as --64 -I . -o "$tmp/inflate.o" elan/inflate.s
as --64 -I . -o "$tmp/sha256.o" mathlib4/sha256.s
ld -m elf_x86_64 -static --build-id=none -s -e _start -o "$tmp/lean-module" \
    "$tmp/cli.o" "$tmp/inflate.o" "$tmp/sha256.o"
ln "$tmp/lean-module" "$out/lean-module"
echo "Built $out/lean-module"
