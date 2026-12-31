#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
export LC_ALL=C
umask 077
out=$(mktemp -d ./Elan-Linux-XXXXXX)
echo "Results in $out"
echo "[1/5] Verify files and rebuild both sets of assembly programs"
sha256sum -c SHA256SUMS.txt >"$out/Files.txt"
cd "$out"
mkdir Bin COFF ELF Objects Export Listing Inputs
@BOOT@
echo "PASS - rebuilt three Windows and three Linux tools." >Report.txt
echo "[2/5] Reassemble @COUNT@ objects and compare assembly, listings and hashes"
while IFS= read -r k; do
  Bin/lean-elan-view build "../Assembly/$k.s" "Objects/$k.o" >>Trace.txt
  Bin/lean-elan-view dump "Objects/$k.o" "Export/$k.s" >>Trace.txt
  cmp "../Assembly/$k.s" "Export/$k.s"
  Bin/lean-elan-view list "Objects/$k.o" "Listing/$k.txt" >>Trace.txt
  cmp "../Listings/$k.txt" "Listing/$k.txt"
  case "$k" in *00|*50|0329|0928) echo "  checked $k";; esac
done <../Names.txt
sha256sum -c ../ObjectHashes.txt >ObjectSums.txt
echo "PASS - @COUNT@ objects, sources, listings and hashes." >>Report.txt
echo "[3/5] Assemble and check @LIBS@ GNU archives"
@LIBRARIES@
echo "PASS - @LIBS@ GNU archives." >>Report.txt
echo "[4/5] Check wrong order and output collisions"
rc=0
Bin/lean-elfar ../Headers/A054.s Unwanted.a Objects/0047.o Objects/0046.o >WrongOrder.txt 2>&1 || rc=$?
test "$rc" -eq 1 && test ! -e Unwanted.a || exit 1
rc=0
Bin/lean-elan-view build ../Assembly/0047.s Objects/0046.o >Occupied.txt 2>&1 || rc=$?
test "$rc" -eq 1 || exit 1
echo '@FIRST@  Objects/0046.o' | sha256sum -c -
echo "PASS - changed order refused and occupied object preserved." >>Report.txt
@LINK@
cat Report.txt
