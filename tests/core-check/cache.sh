#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
bin=$1
lean=$2
leantar=$3
work=$4
test "$("$lean" --githash)" = 6caaee842e9495688c1567e78c0e68dbb96942aa
test "$("$leantar" --version)" = 'leantar 0.1.15'
test -z "$(nm -u "$bin")"
if readelf -lW "$bin" | grep -Eq 'INTERP|DYNAMIC'; then
    echo 'expected a statically linked cache checker' >&2
    exit 1
fi
mkdir -p "$work"
cp "$here/cacheCases.lean" "$work/CacheCases.lean"
"$lean" -j1 --root="$work" -o "$work/CacheCases.olean" "$work/CacheCases.lean"
python3 "$here/cache.py" "$bin" "$leantar" "$work" "$lean"
