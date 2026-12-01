#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Compare each public batch against single-archive exports. Mutate the actual
# archives at a known point in the batch, without tracing or timing assumptions.
set -eu
bin=$1
cd "$2"
cli="$bin/mathlib-catalog"
for module in A B C D E F; do
    "$bin/mathlib-ltar" --terms "$module" "cacheStage$module" > "$module.proof"
done
"$cli" build index A B C D E F

# Check that a normal reload after eviction returns the complete graph.
set -- cacheStageA cacheStageB cacheStageA cacheStageC cacheStageA cacheStageB
cat A.proof B.proof A.proof C.proof A.proof B.proof > expected
"$cli" terms index "$@" > out 2> err
cmp expected out
test ! -s err

pad=$(awk 'BEGIN { for (i=0; i<24576; i++) printf "x" }')
printf 'missing\t%s\n' "$pad" > missing
mkfifo stream

# "prefix" holds the exact output before the missing row. After those bytes
# are read, the row cannot fit in the 4 KiB FIFO or the 8 KiB CLI buffer.
# All prefix modules have been read, and the next request has yet to start.
run_with_changes() {
    changed=$1
    shift
    ( "$bin/catalog-test-pipe" && exec "$cli" terms index "$@" ) > stream 2> err &
    worker=$!
    exec 3<stream
    dd bs="$(wc -c < prefix)" count=1 iflag=fullblock status=none <&3 > out
    cmp prefix out
    for archive in $changed; do
        cp "$archive" "$archive.before"
        printf '\000changed-comment\000' >> "$archive"
    done
    cat <&3 >> out
    exec 3<&-
    status=0
    wait "$worker" || status=$?
    for archive in $changed; do mv "$archive.before" "$archive"; done
}

expect_stale() {
    test "$status" -eq 2
    printf 'mathlib-catalog: archive differs from indexed snapshot: %s/%s\n' \
        "$(pwd -P)" "$1" | cmp - err
}

# A and B both change. A must be reused twice, including after loading C.
# The post-B hit on A makes B least recently used, so its reload sees the edit.
cat A.proof B.proof > prefix
run_with_changes 'A B' cacheStageA cacheStageB "$pad" cacheStageA cacheStageC cacheStageA cacheStageB
cat prefix missing A.proof C.proof A.proof > expected
cmp expected out
expect_stale B

# A+D fit exactly in 64 MiB when both images are rounded to pages. A+E fit
# by raw byte count but exceed the budget by one mapped page. F alone exceeds
# the budget. Check the fixture sizes too, in case the module layout changes.
size_of() { "$bin/mathlib-ltar" --cat "$1" lib/Tiny.olean | wc -c; }
pages() { echo $(( ($1 + 4095) / 4096 )); }
limit=$((64 * 1024 * 1024))
a=$(size_of A); d=$(size_of D); e=$(size_of E); f=$(size_of F)
test $(( $(pages "$a") + $(pages "$d") )) -eq $((limit / 4096))
test $(( a + e )) -le "$limit"
test $(( $(pages "$a") + $(pages "$e") )) -eq $((limit / 4096 + 1))
test "$f" -gt "$limit"

cat A.proof D.proof > prefix
run_with_changes A cacheStageA cacheStageD "$pad" cacheStageA
cat prefix missing A.proof > expected
cmp expected out
test "$status" -eq 1
test ! -s err

cat A.proof E.proof > prefix
run_with_changes A cacheStageA cacheStageE "$pad" cacheStageA
cat prefix missing > expected
cmp expected out
expect_stale A

cp F.proof prefix
run_with_changes F cacheStageF "$pad" cacheStageF cacheStageA cacheStageF
cat prefix missing F.proof A.proof > expected
cmp expected out
expect_stale F
printf '%s\n' 'catalog cache hits, LRU eviction, page budget and stale reload passed'
