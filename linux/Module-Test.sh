#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./Module-test.XXXXXX)
echo "Output $out"
./lean-module --help >/dev/null
./lean-module --verify-all Example.zip
./lean-module --find Example.zip mo.u
./lean-module --verify Example.zip Demo.Unit
./lean-module --extract Example.zip m000000 "$out/Demo"
cmp Example.s "$out/Demo/Code.s"
cmp Example.o "$out/Demo/Module.o"
cmp Example.txt "$out/Demo/Listing.txt"
reject() {
    rc=0
    ./lean-module --extract "$@" >/dev/null 2>&1 || rc=$?
    test "$rc" = 1
}
reject Example.zip Demo.Unit "$out/Demo"
cmp Example.o "$out/Demo/Module.o"
reject Example.zip Missing "$out/Invalid"
reject Example.txt m000000 "$out/Invalid"
test ! -e "$out/Invalid"
rc=0
./lean-module --verify-all Example.txt >/dev/null 2>&1 || rc=$?
test "$rc" = 1
echo "PASS - native ZIP search, verification, extraction, exact bytes and negative checks"
