#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Take seven stage 152 programs, a pinned musl root and an external C compiler.
set -eu
if test "$#" -lt 2 || test "$#" -gt 3; then
    echo 'Usage: sh Check.sh REBUILD-DIR MUSL-SYSROOT [--locked]' >&2
    exit 2
fi
programs=$(cd "$1" && pwd -P)
root=$(cd "$2" && pwd -P)
locked=no
if test "$#" = 3; then
    test "$3" = --locked || exit 2
    locked=yes
fi
cd "$(dirname "$0")"
here=$PWD
umask 077
work=$(mktemp -d "$here/Compile-XXXXXXXX")
echo "Test folder $work"
report=$work/Report.txt
export LC_ALL=C
unset LD_PRELOAD LEAN_SRC_PATH
sha256sum -c SHA256SUMS.txt > "$work/Verified.txt"
sha256sum -c Cases.sha256 >> "$work/Verified.txt"
(cd "$root" && sha256sum -c "$here/Shared.sha256") >> "$work/Verified.txt"
mkdir "$work/lib"
while read -r so file
do
    cp "$root/usr/lib/$file" "$work/lib/$so"
done < Names.txt
while read -r group app unit hash
do
    printf '%s  %s\n' "$hash" "$programs/bin/$app" | sha256sum -c -
done < Profiles/Targets.txt
for item in fieldview inflate sha256
do
    Seeds/lean-fields build "Viewer/$item.s" "$work/$item.o"
done
viewer=$work/lean-fieldview
Seeds/lean-link-elf --expect eb8832c6471f73985fbd28da364e7e592df900e52175142f724a6425cb816c0e _start "$viewer" "$work/fieldview.o" "$work/inflate.o" "$work/sha256.o"
echo 'PASS - all seven linked programs and a rebuilt field viewer.' > "$report"
cp -r Example/. "$work/"
cd "$work"
export HOME="$work" LEAN_PATH="$work" LEAN_SYSROOT="$here/Store" LEAN_NUM_THREADS=1
export LEAN_CC="${LEAN_CC:-gcc}"
launch() {
    app=$1
    shift
    "$root/lib/ld-musl-x86_64.so.1" --library-path "$work/lib" "$programs/bin/$app" "$@"
}
launch lean --version > Lean.txt
launch lake --version > Lake.txt
grep -F 'Lean (version 4.39.0' Lean.txt
grep -F 'Lake version' Lake.txt
read -r inputs < "$here/Numbers.txt"
set -f
# The 264 decimal arguments have been verified above.
# shellcheck disable=SC2086
launch everything $inputs > Results.txt
cmp Results.txt "$here/Expected.txt"
if launch everything invalid; then exit 1; else test "$?" -eq 2; fi
echo 'PASS - Lean, Lake and 264 Mathlib predictions. Invalid input rejected.' >> "$report"

launch lean -j1 -o Rebuilt.olean -c Rebuilt.c Rebuilt.lean
cmp "$here/Expected/Rebuilt.c" Rebuilt.c
if launch lean -j1 -o Wrong.olean -c Wrong.c Wrong.lean > Wrong.txt 2>&1; then exit 1; fi
test ! -e Wrong.olean && test ! -e Wrong.c || exit 1
grep -qi 'type mismatch' Wrong.txt
mkdir delayed
cp -r Init Rebuilt.lean "$here/Setup.json" delayed/
(
    cd delayed
    export LEAN_PATH="$PWD"
    launch lean -j1 -Dcompiler.postponeCompile=true -o Rebuilt.olean Rebuilt.lean
    launch leanir Setup.json Rebuilt.ir Rebuilt.c
    test -s Rebuilt.ir
    test -s Rebuilt.ir.sig
    cmp ../Rebuilt.c Rebuilt.c
)
grep -q l_Rebuilt_twice Rebuilt.c
echo 'PASS - immediate and deferred compilation give identical C. Bad proof refused.' >> "$report"

launch leanexport Rebuilt -- Rebuilt.twice Rebuilt.identity Rebuilt.order > Proofs.jsonl
# These are expression IDs for this exact export only. Bind the full input before editing.
echo '6c7f5bf064e205bcf0f48cd8d4af9aecf1eced6adb221bf882cffcdf4e65040c  Proofs.jsonl' | sha256sum -c -
sed '$s/"value":1444/"value":1426/' Proofs.jsonl > Equivalent.jsonl
sed '$s/"value":1444/"value":295/' Proofs.jsonl > Mismatch.jsonl
echo '8a7cc7d3eb79bb074c9fab496f87eac7b05ef6c4c2b88b239394c862638b4a28  Equivalent.jsonl' | sha256sum -c -
echo '5eb455f8eb98f3ea5c873895931689f2cbc357ff7cb244578f56509bd5660bc7  Mismatch.jsonl' | sha256sum -c -
launch leanchecker --from-export Proofs.jsonl > Original.txt
launch leanchecker --from-export Equivalent.jsonl > Equivalent.txt
launch leanchecker --silent --from-export Proofs.jsonl > Silent.txt
test ! -s Silent.txt
cmp Original.txt Equivalent.txt
grep -q 'Lean default kernel accepts the solution' Original.txt
if launch leanchecker --from-export Mismatch.jsonl > Mismatch.txt 2>&1; then exit 1; else test "$?" = 1; fi
grep -q 'declaration type mismatch' Mismatch.txt
grep -q 'Rebuilt.order' Mismatch.txt
echo 'PASS - original and equivalent proof accepted. A different theorem was refused.' >> "$report"

launch leanc --print-cflags > CFlags.txt
launch leanc --version > Compiler.txt
head -n 1 Compiler.txt
compile() {
    launch leanc --sysroot="$root" -I"$LEAN_SYSROOT/include" -O1 -fno-asynchronous-unwind-tables -fno-ident "$@"
}
compile -c Rebuilt.c -o Direct.o
compile -S Rebuilt.c -o Native.s
as --64 -o Native.o Native.s
cmp Native.o Direct.o
"$viewer" dump Direct.o Rebuilt.s
"$viewer" build Rebuilt.s Restored.o
"$viewer" check Restored.o Rebuilt.s
cmp Direct.o Restored.o
"$viewer" list Restored.o Rebuilt.txt
sha256sum Rebuilt.c Direct.o Native.s Native.o Rebuilt.s Restored.o Rebuilt.txt > Digests.txt
if test "$locked" = yes; then
    echo '6d11ebb19e4ff7baa9c8773598c64c3fe838a353f3bd9639e54efdb87e171898  Direct.o' | sha256sum -c -
    echo 'ab969083164f14fa09d3b915fecb49107334bd6d2a6f09ca00fc0cb0f4309c25  Rebuilt.s' | sha256sum -c -
    echo 'b87787f34ccdb8343a791b2dbea933b60b70ebb47069d28be2e0dbe604952f51  Rebuilt.txt' | sha256sum -c -
fi
echo 'PASS - leanc and GCC, GNU assembly and field assembly give the same ELF object.' >> "$report"
cat Digests.txt "$report"
