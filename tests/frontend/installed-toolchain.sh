#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Install an assembly checker from a release tar and run it through normal Elan selection.
set -eu
manager=$(realpath "$1")
checker=$(realpath "$2")
proxy=$(dirname "$manager")/lean
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
trap 'exit 1' HUP INT TERM

package=lean-4.19.0-linux
encoded=leanprover--lean4---v4.19.0
mkdir -p "$w/payload/$package/bin" "$w/archives" "$w/project/nested" "$w/path" "$w/home"
cp "$checker" "$w/payload/$package/bin/lean"
tar --format=ustar -C "$w/payload" -cf "$w/archives/$encoded.tar" "$package"
isolated() {
    env -i HOME="$w/home" ELAN_HOME="$w/elan" ELAN_DIST_ARCHIVE_DIR="$w/archives" \
        PATH="$w/path" "$@"
}
isolated "$manager" toolchain install 4.19.0
test -x "$w/elan/toolchains/$encoded/bin/lean"
cmp "$checker" "$w/elan/toolchains/$encoded/bin/lean"
rm -rf "$w/payload" "$w/archives/$encoded.tar"
isolated "$manager" toolchain install 4.19.0
printf '%s\n' 'leanprover/lean4:v4.19.0' > "$w/project/lean-toolchain"
cd "$w/project/nested"
echo 'theorem portInstalledOk (p : Prop) : p → p := fun h => h' > Good.lean
echo 'theorem portInstalledBad (p q : Prop) (h : p) : q := h' > Bad.lean
isolated "$proxy" Good.lean > good.out 2> good.err
test ! -s good.out && test ! -s good.err
rc=0
isolated "$proxy" Bad.lean > bad.out 2> bad.err || rc=$?
test "$rc" = 1 && test ! -s bad.out && grep -q 'proof type mismatch' bad.err
echo 'The installed assembly toolchain accepted and rejected the expected Lean sources.'
