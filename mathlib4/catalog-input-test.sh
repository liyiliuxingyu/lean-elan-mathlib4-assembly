#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
catalog=$1
work=$2
cd "$work"
"$catalog" build index A B

# All stream operations share argument mode's spellings, order, precedence
# and nonfatal status across module changes and duplicate requests.
set -- cacheStageA cacheStageB '«cacheStageA»' absent cacheStageB
printf '%s\0' "$@" > names
for op in lookup terms replay decide-prop; do
    rc=0
    "$catalog" "$op" index "$@" > expected || rc=$?
    test "$rc" -eq 1
    rc=0
    "$catalog" --stdin0 "$op" index < names > actual || rc=$?
    test "$rc" -eq 1
    cmp expected actual
    "$catalog" --stdin0 "$op" index < /dev/null > actual
    test ! -s actual
done

# Delimiters adjacent to both sides of a read boundary, followed by one
# name larger than Linux's maximum length for a single execve argument.
for n in 65535 65536 150000; do
    head -c "$n" /dev/zero | tr '\0' 'x' > long
    { cat long; printf '\0cacheStageB\0'; } > names
    { printf 'missing\t'; cat long; printf '\n'; "$catalog" lookup index cacheStageB; } > expected
    rc=0
    "$catalog" --stdin0 lookup index < names > actual || rc=$?
    test "$rc" -eq 1
    cmp expected actual
done

fail() {
    rc=0
    "$catalog" "$@" > actual 2> error || rc=$?
    test "$rc" -eq 2 && test -s error
}
"$catalog" lookup index cacheStageA > expected
for bad in '\0' 'x..y\0' 'unterminated'; do
    printf 'cacheStageA\0%b' "$bad" > names
    fail --stdin0 lookup index < names
    cmp expected actual
done
grep -q 'final NUL' error
fail --stdin0 lookup index < .
grep -q 'read standard input' error
for op in build stats term certify-prop; do
    fail --stdin0 "$op" index < /dev/null
done
fail --stdin0 lookup index extra < /dev/null
MATHLIB_CATALOG_CACHE_MODULES=65 fail --stdin0 replay index < /dev/null
grep -q '1..64' error
printf 'cacheStageA\0' > names
rc=0
"$catalog" --stdin0 lookup index < names > /dev/full 2> error || rc=$?
test "$rc" -eq 2

# Force a read boundary with a live producer. A result is already available
# before EOF. The next A can use its resident decoded image after A is moved.
"$catalog" terms index cacheStageA > first
"$catalog" terms index cacheStageB cacheStageA > expected
mkfifo requests results
"$catalog" --stdin0 terms index < requests > results &
pid=$!
exec 3>requests 4<results
printf 'cacheStageA\0' >&3
head -n "$(wc -l < first)" <&4 > actual
cmp first actual
mv A removed
printf 'cacheStageB\0cacheStageA\0' >&3
exec 3>&-
cat <&4 > actual
exec 4<&-
wait "$pid"
cmp expected actual
printf '%s\n' 'catalog NUL stream, long records, input errors and cross-module snapshot tests passed'
