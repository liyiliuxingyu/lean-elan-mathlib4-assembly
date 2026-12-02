#!/bin/sh
# Check the native frontend in file and stdin modes. Supply Lean 4.19.0
# as a second argument to independently check the fixture classifications.
set -eu

if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
    echo "usage: $0 NATIVE_FRONTEND [LEAN]" >&2
    exit 2
fi
native=$1
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' 0
trap 'exit 1' HUP INT TERM

check() {
    mode=$1
    shift
    status=0
    "$@" >"$tmp/stdout" 2>"$tmp/stderr" || status=$?
    if [ "$status" -ne "$expected" ]; then
        echo "$case_name ($mode): expected exit $expected, got $status" >&2
        cat "$tmp/stdout" "$tmp/stderr" >&2
        exit 1
    fi
    if [ "$mode" != upstream ] && [ "$expected" -eq 0 ] &&
        { [ -s "$tmp/stdout" ] || [ -s "$tmp/stderr" ]; }; then
        echo "$case_name ($mode): successful check produced output" >&2
        cat "$tmp/stdout" "$tmp/stderr" >&2
        exit 1
    fi
}

count=0
for class in accept reject; do
    case "$class" in
        accept) expected=0 ;;
        reject) expected=1 ;;
    esac
    for path in "$here/$class"/*.lean; do
        case_name=$class/${path##*/}
        check file "$native" "$path"
        check stdin "$native" <"$path"
        if [ "$#" -eq 2 ]; then
            check upstream "$2" "$path"
        fi
        count=$((count + 1))
    done
done
echo "Passed $count frontend fixtures in file and stdin modes."
