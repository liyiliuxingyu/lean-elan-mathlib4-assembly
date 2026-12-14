#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
archive=$1
work=$2
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
mkdir -p "$work"
python3 "$here/cases.py" > "$work/cases.txt"
"${CC:-cc}" -std=c11 -O2 -Wall -Wextra -Werror "$here/driver.c" "$archive" -o "$work/core-driver"
"$work/core-driver" < "$work/cases.txt" > "$work/checked.txt"
cut -d'|' -f1-5 "$work/checked.txt" | cmp "$work/cases.txt" -
