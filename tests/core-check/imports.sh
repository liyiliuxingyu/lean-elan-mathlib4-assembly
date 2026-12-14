#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
bin=$1
lean=$2
leantar=$3
work=$4
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
test "$("$lean" --githash)" = 6caaee842e9495688c1567e78c0e68dbb96942aa
test "$("$leantar" --version)" = 'leantar 0.1.15'

rm -rf "$work"
mkdir -p "$work"
cp "$here"/cacheImportLeaf.lean "$work/CacheImportLeaf.lean"
cp "$here"/cacheImportMiddle.lean "$work/CacheImportMiddle.lean"
cp "$here"/cacheImportRoot.lean "$work/CacheImportRoot.lean"
cp "$here"/cacheCycleX.lean "$work/CycleX.lean"
cp "$here"/cacheCycleA.lean "$work/CycleA.lean"
cp "$here"/cacheCycleB.lean "$work/CycleB.lean"
cp "$here"/cacheCycleRoot.lean "$work/CycleRoot.lean"
cp "$here"/cacheCollisionA.lean "$work/CacheCollisionA.lean"
cp "$here"/cacheCollisionB.lean "$work/CacheCollisionB.lean"
cp "$here"/cacheCollisionRoot.lean "$work/CacheCollisionRoot.lean"
(
  cd "$work"
  "$lean" -j1 -o CacheImportLeaf.olean CacheImportLeaf.lean
  LEAN_PATH="$work" "$lean" -j1 -o CacheImportMiddle.olean CacheImportMiddle.lean
  LEAN_PATH="$work" "$lean" -j1 -o CacheImportRoot.olean CacheImportRoot.lean
  "$lean" -j1 -o CycleX.olean CycleX.lean
  LEAN_PATH="$work" "$lean" -j1 -o CycleA.olean CycleA.lean
  LEAN_PATH="$work" "$lean" -j1 -o CycleB.olean CycleB.lean
  LEAN_PATH="$work" "$lean" -j1 -o CycleRoot.olean CycleRoot.lean
  "$lean" -j1 -o CacheCollisionA.olean CacheCollisionA.lean
  "$lean" -j1 -o CacheCollisionB.olean CacheCollisionB.lean
  LEAN_PATH="$work" "$lean" -j1 -o CacheCollisionRoot.olean CacheCollisionRoot.lean
)
for stem in CacheImportLeaf CacheImportMiddle CacheImportRoot; do
  printf '%s' 12345 >"$work/$stem.trace"
  (cd "$work" && "$leantar" "$stem.ltar" "$stem.trace" "$stem.olean")
done

expect() {
  status=$1
  shift
  rc=0
  "$bin" "$@" >"$work/out" 2>"$work/err" || rc=$?
  test "$rc" = "$status"
  test ! -s "$work/out"
  if test "$status" = 0; then test ! -s "$work/err"; fi
}

root=$work/CacheImportRoot.olean
middle="CacheImportMiddle=$work/CacheImportMiddle.olean"
leaf="CacheImportLeaf=$work/CacheImportLeaf.olean"

# A direct and a transitive theorem dependency both need their complete,
# declared import path. Argument order does not affect graph reachability.
expect 0 "$root" CacheImportRoot.direct "$middle" "$leaf"
expect 0 "$root" CacheImportRoot.transitive "$leaf" "$middle"
expect 0 "$root" CacheImportRoot.transitiveLevel "$middle" "$leaf"
expect 0 "$work/CacheImportRoot.ltar" CacheImportRoot.direct \
  "CacheImportMiddle=$work/CacheImportMiddle.ltar" "CacheImportLeaf=$work/CacheImportLeaf.ltar"
expect 0 "$root" CacheImportRoot.transitive \
  "CacheImportLeaf=$work/CacheImportLeaf.ltar" "CacheImportMiddle=$work/CacheImportMiddle.ltar"
expect 0 "$work/CacheImportRoot.ltar" CacheImportRoot.transitiveLevel "$middle" "$leaf"

# The same valid image cannot be injected under a non-imported module name.
expect 1 "$root" CacheImportRoot.transitive "Injected=$work/CacheImportLeaf.olean" "$middle"
# A missing intermediate vertex cannot manufacture a transitive edge.
expect 1 "$root" CacheImportRoot.transitive "$leaf"
# A missing leaf invalidates the middle theorem rather than trusting its type.
expect 1 "$root" CacheImportRoot.direct "$middle"
# Duplicate logical modules and malformed specs are input errors.
expect 2 "$root" CacheImportRoot.direct "$middle" "$middle"
expect 2 "$root" CacheImportRoot.direct "CacheImportMiddle.=$work/CacheImportMiddle.olean"

# All supplied images are parsed before checking. Truncated transitive input is
# an input failure, not a successful proof or an ordinary unsupported result.
head -c 95 "$work/CacheImportLeaf.olean" >"$work/Truncated.olean"
expect 2 "$root" CacheImportRoot.direct "$middle" "CacheImportLeaf=$work/Truncated.olean"

# The original images are valid and acyclic. Rewriting equal-sized serialized
# module names makes A import B and B import A without changing file layout.
# The supplied environment must be rejected before any declaration is trusted.
python3 "$here/mutate_name.py" "$work/CycleA.olean" CycleX CycleB >/dev/null
python3 "$here/mutate_name.py" "$work/CycleB.olean" CycleX CycleA >/dev/null
expect 2 "$work/CycleRoot.olean" CycleRoot.use \
  "CycleA=$work/CycleA.olean" "CycleB=$work/CycleB.olean"

# Two separately valid imported modules are changed to publish the same full
# declaration name. Full-name lookup must reject the duplicate environment.
python3 "$here/mutate_name.py" "$work/CacheCollisionB.olean" ClashB ClashA >/dev/null
expect 1 "$work/CacheCollisionRoot.olean" CollisionRoot.use \
  "CacheCollisionA=$work/CacheCollisionA.olean" \
  "CacheCollisionB=$work/CacheCollisionB.olean"

echo 'lean-cache-check: 16 cross-module import cases passed'
