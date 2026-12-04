#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
bin=$1
sample=$2
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
cp "$sample" good.ltar
# Replace just the second proof's constructor by a same-length unknown name.
python3 - <<'PY'
from pathlib import Path
raw = Path("good.ltar").read_bytes()
assert raw.count(b"intro\0") == 2
head, _, tail = raw.rpartition(b"intro\0")
Path("mixed.ltar").write_bytes(head + b"intrX\0" + tail)
# Only the second declaration has this prefix. Its replacement is valid in a
# Lean Name but contains a closing guillemet outside the CLI's query grammar.
assert raw.count(b"Other\0") == 1
Path("unnamable.ltar").write_bytes(raw.replace(b"Other\0", "a»bc\0".encode()))
PY
for case in good mixed unnamable; do
    "$bin/mathlib-ltar" --cat "$case.ltar" lib/Tiny.olean > "$case.olean"
done
for ext in olean ltar; do
    reader="$bin/mathlib-$ext"
    "$reader" --replay-all "good.$ext" > out
    printf 'verified-closed\t0\nverified-closed\t2\n' | cmp - out
    "$reader" --replay-all "unnamable.$ext" > unnamable.out
    cmp out unnamable.out
    rc=0
    "$reader" --replay-all "mixed.$ext" > out || rc=$?
    test "$rc" = 1
    printf 'verified-closed\t0\nunverified\t2\n' | cmp - out
    for bad in arity corrupt output; do
        rc=0
        case "$bad" in
          arity) "$reader" --replay-all "good.$ext" extra > out 2> err || rc=$? ;;
          corrupt) "$reader" --replay-all /dev/null > out 2> err || rc=$? ;;
          output) "$reader" --replay-all "good.$ext" > /dev/full 2> err || rc=$? ;;
        esac
        test "$rc" = 2 && test -s err
    done
done

# The third declaration has a broken pointer: the first completed row remains.
python3 - <<'PYDATA'
import struct
from pathlib import Path
data = bytearray(Path("good.olean").read_bytes())
base, root = struct.unpack_from("<QQ", data, 80)
constants, = struct.unpack_from("<Q", data, root - base + 24)
struct.pack_into("<Q", data, constants - base + 24 + 2 * 8, 0)
Path("broken.olean").write_bytes(data)
PYDATA
rc=0
"$bin/mathlib-olean" --replay-all broken.olean > out 2> err || rc=$?
test "$rc" = 2 && test -s err
printf 'verified-closed\t0\n' | cmp - out
echo 'module-wide replay checked ordinals, names outside the query grammar, non-theorems, damaged records and I/O'
