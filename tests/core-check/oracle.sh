#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
archive=$1
lean=$2
work=$3
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
test "$("$lean" --githash)" = 6caaee842e9495688c1567e78c0e68dbb96942aa
sh "$here/check.sh" "$archive" "$work"
"$lean" --run "$here/Oracle.lean" "$work/checked.txt"
python3 "$here/randomized.py" "$work/cases.txt" > "$work/randomized.txt"
"$work/core-driver" --report < "$work/randomized.txt" > "$work/randomized-result.txt"
test "$(wc -l < "$work/randomized-result.txt")" = 30000
cut -d'|' -f1,4,5 "$work/randomized.txt" > "$work/inputs.txt"
cut -d'|' -f1,4,5 "$work/randomized-result.txt" | cmp "$work/inputs.txt" -
"$lean" --run "$here/Oracle.lean" "$work/randomized-result.txt"
