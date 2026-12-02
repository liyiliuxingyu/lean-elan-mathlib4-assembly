#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Usage: sh check.sh [--emit] LEAN4_GIT ELAN_GIT MATHLIB4_GIT
set -eu
export LC_ALL=C
mode=check
if [ "${1-}" = --emit ]; then mode=emit; shift; fi
if [ "$#" != 3 ]; then
    echo 'usage: check.sh [--emit] LEAN4_GIT ELAN_GIT MATHLIB4_GIT' >&2
    exit 2
fi
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
trap 'exit 1' HUP INT TERM

inventory() {
    project=$1 directory=$2 commit=$3 tree=$4
    actual=$(git -C "$directory" rev-parse --verify "$commit^{tree}")
    if [ "$actual" != "$tree" ]; then
        echo "unexpected root tree for $project ($actual)" >&2
        exit 1
    fi
    git -C "$directory" -c core.quotePath=false ls-tree --full-tree -r "$commit" > "$work/entries"
    digest=$(sha256sum "$work/entries")
    count=$(awk 'END { print NR }' "$work/entries")
    printf '%s\t%s\t%s\t%s\n' "$project" ALL "$count" "${digest%% *}"
    awk -v project="$project" -F '\t' -f "$here/group.awk" "$work/entries" > "$work/groups"
    sort "$work/groups"
}

{
    printf 'project\tgroup\tentries\tgit_ls_tree_sha256\n'
    inventory lean4 "$1" 6caaee842e9495688c1567e78c0e68dbb96942aa 14b4c594859f28e29ea4cbe751e0f49b45004912
    inventory elan "$2" 227caca133724d5516bee25c2aeb3e609478f2d8 cf9003cae82cb3e492a9addfdf82d6049e4e437c
    inventory mathlib4 "$3" c44e0c8ee63ca166450922a373c7409c5d26b00b fdf252e589fb338709bf537ba48ce79a78cbe5e9
} > "$work/report"
if [ "$mode" = emit ]; then
    cat "$work/report"
else
    diff -u "$here/upstream.tsv" "$work/report"
    echo 'all three pinned upstream trees match the inventory'
fi
