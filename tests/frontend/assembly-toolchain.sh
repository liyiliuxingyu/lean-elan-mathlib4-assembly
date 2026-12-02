#!/bin/sh
# Register the assembly frontend, then invoke it through Elan's lean proxy.
set -eu

if [ "$#" -ne 2 ]; then
    echo "usage: $0 ELAN_MANAGER LEAN_CHECK" >&2
    exit 2
fi
manager=$(realpath -- "$1")
checker=$(realpath -- "$2")
proxy=$(dirname -- "$manager")/lean
fixtures=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
test -x "$proxy" && test "$proxy" -ef "$manager" || {
    echo "expected the built lean proxy next to $manager" >&2
    exit 1
}

tmp=$(mktemp -d)
tmp=$(CDPATH= cd -- "$tmp" && pwd)
trap 'rm -rf -- "$tmp"' 0
trap 'exit 1' HUP INT TERM
root="$tmp/toolchain root"
project="$tmp/project"
mkdir -p "$root/bin" "$project/src" "$tmp/empty-path"
ln -s "$checker" "$root/bin/lean"
cp "$fixtures/accept/application.lean" "$project/src/valid proof.lean"
cp "$fixtures/reject/crossed.lean" "$project/src/invalid proof.lean"
printf '%s\n' local-assembly >"$project/lean-toolchain"

# The launched binaries cannot find an alternative lean on PATH. An empty
# environment also isolates the project selection from the caller's overrides.
run() {
    expected=$1
    shift
    actual=0
    env -i ELAN_HOME="$tmp/elan home" PATH="$tmp/empty-path" "$@" \
        >"$tmp/out" 2>"$tmp/err" || actual=$?
    if [ "$actual" -ne "$expected" ]; then
        echo "expected exit $expected, got $actual from $*" >&2
        cat "$tmp/err" >&2
        exit 1
    fi
    cmp /dev/null "$tmp/out"
}

cd "$tmp"
run 0 "$manager" toolchain link local-assembly "$root"
cmp /dev/null "$tmp/err"
cd "$project/src"
run 0 "$proxy" 'valid proof.lean'
cmp /dev/null "$tmp/err"
run 1 "$proxy" 'invalid proof.lean'
printf '%s\n' 'lean-check:1:46: proof type mismatch' | cmp - "$tmp/err"
echo "Assembly Elan selected the project toolchain and returned both proof verdicts."
