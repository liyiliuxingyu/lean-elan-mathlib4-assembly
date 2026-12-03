#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Compile through a published complete cache tree, using only its package paths.
set -euo pipefail
tree=$(realpath -- "$1")
lean=$(command -v "$2")
lean=$(cd "$(dirname "$lean")" && pwd)/$(basename "$lean")
[[ $("$lean" --githash) == 6caaee842e9495688c1567e78c0e68dbb96942aa ]]
export LEAN_PATH="$tree/.lake/build/lib/lean"
for pkg in aesop batteries importGraph LeanSearchClient plausible proofwidgets Qq; do
    dir="$tree/.lake/packages/$pkg/.lake/build/lib/lean"
    [[ -d $dir ]]
    LEAN_PATH+=":$dir"
done
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cp "$(dirname -- "$0")"/../tests/cache/{FullCache,BadCache}.lean "$work/"
cd "$work"
"$lean" -o FullCache.olean FullCache.lean
test -s FullCache.olean
sha256sum FullCache.olean
if "$lean" -o BadCache.olean BadCache.lean > bad.log 2>&1; then
    echo 'unexpected success for the false arithmetic statement' >&2
    exit 1
fi
grep -Fq 'unsolved goals' bad.log
grep -Fq 'False' bad.log
test ! -e BadCache.olean
