#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Observe resident snapshots and stale reloads through the public batch CLI.
set -eu
bin=$1
cli="$bin/mathlib-catalog"
source_dir=$(pwd -P)
dir=$(mktemp -d)
worker=
cleanup() {
    if test -n "$worker"; then
        kill "$worker" 2>/dev/null || :
        wait "$worker" 2>/dev/null || :
    fi
    rm -rf -- "$dir"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
cd "$dir"

# The 64 one-byte suffixes are unique printable query names. Keep the fixture
# artifacts outside the build tree, since concurrent tests reuse the source.
awk 'BEGIN { for (i=48; i<112; i++) printf "%d\t%c\n", i, i }' > names
set --
tab=$(printf '\t')
while IFS="$tab" read -r code suffix; do
    ${AS:-as} --64 ${ASFLAGS:-} --defsym LTAR_FIXTURE_SUFFIX="$code" \
        -o fixture.o "$source_dir/ltar_payload_fixture.s"
    "${OBJCOPY:-objcopy}" -O binary -j .ltar_payload fixture.o "m$code"
    "$bin/mathlib-ltar" --terms "m$code" "cacheStage$suffix" > "m$code.proof"
    set -- "$@" "m$code"
done < names

# Three large images exercise exact, page-rounded-over and single-image-over
# retained-byte boundaries with the actual 64 MiB production limit.
limit=$((64 * 1024 * 1024))
for suffix in x y z; do
    case "$suffix" in
        x) code=120; padding=$((limit - 6144));;
        y) code=121; padding=$((limit - 3072));;
        z) code=122; padding=$limit;;
    esac
    ${AS:-as} --64 ${ASFLAGS:-} --defsym LTAR_FIXTURE_SUFFIX="$code" \
        --defsym LTAR_FIXTURE_PADDING="$padding" \
        -o fixture.o "$source_dir/ltar_payload_fixture.s"
    "${OBJCOPY:-objcopy}" -O binary -j .ltar_payload fixture.o "big-$suffix"
    "$bin/mathlib-ltar" --terms "big-$suffix" "cacheStage$suffix" > "big-$suffix.proof"
    set -- "$@" "big-$suffix"
done

# Invalid configuration is ignored by commands that do not decode query terms.
MATHLIB_CATALOG_CACHE_MODULES=invalid "$cli" build index "$@"
"$cli" stats index > expected
MATHLIB_CATALOG_CACHE_MODULES=invalid "$cli" stats index > out
cmp expected out
"$cli" lookup index cacheStageA > expected
MATHLIB_CATALOG_CACHE_MODULES=invalid "$cli" lookup index cacheStageA > out
cmp expected out

# Invalid term configuration is rejected before opening the index or emitting
# any query rows. Check the diagnostic so a missing-index error cannot pass.
for value in 0 65 -1 +2 2x ' 2' '2 ' 0000 18446744073709551616 \
    999999999999999999999999999999999999999999999999999999999999999; do
    for command in term terms; do
        status=0
        MATHLIB_CATALOG_CACHE_MODULES="$value" "$cli" "$command" absent-index cacheStageA \
            > out 2> err || status=$?
        test "$status" -eq 2
        test ! -s out
        printf '%s\n' 'mathlib-catalog: MATHLIB_CATALOG_CACHE_MODULES must be decimal 1..64' | cmp - err
    done
done

# All configured counts use the same ordered framed output and missing-name
# status. Empty settings follow the unset default; leading zeroes are decimal.
cat m65.proof m66.proof m67.proof m65.proof > expected
printf 'missing\tabsent\n' >> expected
for value in '' 1 2 3 8 64 0002 00064; do
    status=0
    MATHLIB_CATALOG_CACHE_MODULES="$value" "$cli" terms index \
        cacheStageA cacheStageB cacheStageC cacheStageA absent > out 2> err || status=$?
    test "$status" -eq 1
    cmp expected out
    test ! -s err
    MATHLIB_CATALOG_CACHE_MODULES="$value" "$cli" term index cacheStageA > term 2> err
    "$bin/mathlib-ltar" --term m65 cacheStageA > expected-term
    cmp expected-term term
    test ! -s err
done

pad=$(awk 'BEGIN { for (i=0; i<24576; i++) printf "x" }')
printf 'missing\t%s\n' "$pad" > missing
mkfifo stream

# The CLI blocks partway through the oversized missing-name row after prefix
# modules are resident. Archive mutations therefore occur at a fixed query
# boundary, independent of scheduler speed and pipe default capacity.
run_with_changes() {
    slots=$1
    changed=$2
    shift 2
    (
        if test "$slots" = unset; then
            unset MATHLIB_CATALOG_CACHE_MODULES
        else
            MATHLIB_CATALOG_CACHE_MODULES=$slots
            export MATHLIB_CATALOG_CACHE_MODULES
        fi
        "$bin/catalog-test-pipe" && exec "$cli" terms index "$@"
    ) > stream 2> err &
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
    worker=
    for archive in $changed; do mv "$archive.before" "$archive"; done
}

expect_stale() {
    test "$status" -eq 2
    printf 'mathlib-catalog: archive differs from indexed snapshot: %s/%s\n' \
        "$(pwd -P)" "$1" | cmp - err
}

# With one slot, loading B evicts A. Its changed archive must be reloaded.
cat m65.proof m66.proof > prefix
run_with_changes 1 m65 cacheStageA cacheStageB "$pad" cacheStageA
cat prefix missing > expected
cmp expected out
expect_stale m65

# Unset, empty and explicit two slots preserve the previous two-entry LRU.
for slots in unset '' 2; do
    cat m65.proof m66.proof > prefix
    run_with_changes "$slots" 'm65 m66' \
        cacheStageA cacheStageB "$pad" cacheStageA cacheStageC cacheStageA cacheStageB
    cat prefix missing m65.proof m67.proof m65.proof > expected
    cmp expected out
    expect_stale m66
done

# The hit on A makes B least recently used. D replaces B while C remains.
cat m65.proof m66.proof m67.proof > prefix
run_with_changes 3 'm65 m66 m67' \
    cacheStageA cacheStageB cacheStageC "$pad" \
    cacheStageA cacheStageD cacheStageA cacheStageC cacheStageB
cat prefix missing m65.proof m68.proof m65.proof m67.proof > expected
cmp expected out
expect_stale m66

# Repeat the same residency/recency checks with eight slots and a ninth module.
cat m65.proof m66.proof m67.proof m68.proof m69.proof m70.proof m71.proof m72.proof > prefix
run_with_changes 8 'm65 m66 m67 m68 m69 m70 m71 m72' \
    cacheStageA cacheStageB cacheStageC cacheStageD cacheStageE cacheStageF cacheStageG cacheStageH \
    "$pad" cacheStageA cacheStageI cacheStageA cacheStageH cacheStageB
cat prefix missing m65.proof m73.proof m65.proof m72.proof > expected
cmp expected out
expect_stale m66

# At the upper bound all 64 snapshots survive edits and a second full pass.
: > prefix
changed=
set --
while IFS="$tab" read -r code suffix; do
    cat "m$code.proof" >> prefix
    changed="$changed m$code"
    set -- "$@" "cacheStage$suffix"
done < names
set -- "$@" "$pad"
while IFS="$tab" read -r code suffix; do
    set -- "$@" "cacheStage$suffix"
done < names
run_with_changes 64 "$changed" "$@"
cat prefix missing prefix > expected
cmp expected out
test "$status" -eq 1
test ! -s err

size_of() { "$bin/mathlib-ltar" --cat "$1" lib/Tiny.olean | wc -c; }
pages() { echo $(( ($1 + 4095) / 4096 )); }
a=$(size_of m65); x=$(size_of big-x); y=$(size_of big-y); z=$(size_of big-z)
test $(( $(pages "$a") + $(pages "$x") )) -eq $((limit / 4096))
test $(( a + y )) -le "$limit"
test $(( $(pages "$a") + $(pages "$y") )) -eq $((limit / 4096 + 1))
test "$z" -gt "$limit"

cat m65.proof big-x.proof > prefix
run_with_changes 8 m65 cacheStageA cacheStagex "$pad" cacheStageA
cat prefix missing m65.proof > expected
cmp expected out
test "$status" -eq 1
test ! -s err

cat m65.proof big-y.proof > prefix
run_with_changes 8 m65 cacheStageA cacheStagey "$pad" cacheStageA
cat prefix missing > expected
cmp expected out
expect_stale m65

# The byte budget can evict several entries even with unused module slots.
# A and B are oldest; C remains beside the exact-budget large image.
cat m65.proof m66.proof m67.proof big-x.proof > prefix
run_with_changes 8 'm65 m66 m67' \
    cacheStageA cacheStageB cacheStageC cacheStagex "$pad" cacheStageC cacheStageA
cat prefix missing m67.proof > expected
cmp expected out
expect_stale m65

cp big-z.proof prefix
run_with_changes 8 big-z cacheStagez "$pad" cacheStagez cacheStageA cacheStagez
cat prefix missing big-z.proof m65.proof > expected
cmp expected out
expect_stale big-z
printf '%s\n' 'catalog configured 1/2/3/8/64 slots, LRU snapshots, byte budget and invalid settings passed'
