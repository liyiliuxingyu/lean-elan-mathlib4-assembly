#!/bin/sh
# SPDX-License-Identifier: MIT OR Apache-2.0
# Compare the installed and active headings using a real Linux pseudoterminal.
set -eu
manager=$1
oracle=$2
base=$(mktemp -d)
trap 'rm -rf -- "$base"' EXIT
cd "$base"
base=$(pwd -P)
export HOME="$base/home" ELAN_HOME="$base/elan" LC_ALL=C LEAN_RECURSION_COUNT=0
unset ELAN_TOOLCHAIN TERMINFO TERMINFO_DIRS RUST_BACKTRACE
export SHELL=/bin/sh
mkdir -p "$HOME" "$ELAN_HOME/toolchains/leanprover--lean4---v4.1.0" \
    "$ELAN_HOME/toolchains/leanprover--lean4---v4.2.0"
printf 'version = "12"\n[overrides]\n' > "$ELAN_HOME/settings.toml"
"$oracle" --version | grep '^elan 4\.2\.4 ' >/dev/null

# Compile the same two terminfo capabilities under three independently
# searchable roots. Install them explicitly under a letter or hex directory
# so the test also works on hosts whose tic uses the other layout.
term_name=show-test-console
make_entry() {
    label=$1 number=$2 subdir=$3
    mkdir -p "$base/stage-$label" "$base/$label/$subdir"
    printf '%s|Elan test terminal,\n\tbold=<B%s>, sgr0=<R%s>,\n' \
        "$term_name" "$number" "$number" > "$base/source"
    tic -o "$base/stage-$label" "$base/source"
    cp "$base/stage-$label"/*/"$term_name" "$base/$label/$subdir/$term_name"
}
make_entry custom 1 s
make_entry search 2 s
make_entry hex 3 73

run_show() {
    # script -e propagates the child's status. The slave's output translation
    # is disabled so cmp sees the original LF bytes, and fd 2 stays separate.
    export SHOW_BIN="$1" SHOW_ERR="$base/$2.err"
    case "$mode" in
        tty) timeout 15s script -qec \
            'stty -opost && exec "$SHOW_BIN" show </dev/null 2>"$SHOW_ERR"' \
            /dev/null </dev/null > "$base/$2.out" ;;
        file) timeout 15s "$SHOW_BIN" show </dev/null > "$base/$2.out" 2>"$SHOW_ERR" ;;
    esac
}
screen() {
    printf '%sinstalled toolchains\n--------------------\n\n%s' "$1" "$2"
    printf 'leanprover/lean4:v4.1.0\nleanprover/lean4:v4.2.0\n\n'
    printf '%sactive toolchain\n----------------\n\n%s' "$1" "$2"
    printf 'no active toolchain\n\n'
}
check() (
    export TERM="$1"
    if test -n "$2"; then export TERMINFO="$2"; fi
    if test -n "$3"; then export TERMINFO_DIRS="$3"; fi
    mode=$4
    run_show "$oracle" reference
    run_show "$manager" assembly
    test ! -s "$base/reference.err"
    cmp "$base/reference.err" "$base/assembly.err"
    cmp "$base/reference.out" "$base/assembly.out"
    case "$5" in
        host) ;;  # Host xterm definitions vary. Compare them to the oracle.
        plain) screen '' '' > "$base/expected"; cmp "$base/expected" "$base/assembly.out" ;;
        *) screen "<B$5>" "<R$5>" > "$base/expected"; cmp "$base/expected" "$base/assembly.out" ;;
    esac
)
check dumb '' '' tty plain
check xterm '' '' tty host
check xterm-kitty '' '' tty host
check "$term_name" "$base/custom" '' tty 1
check "$term_name" '' "$base/absent:$base/search" tty 2
check "$term_name" "$base/custom" "$base/search" tty 1
check "$term_name" '' "$base/hex" tty 3
check "$term_name" "$base/custom" '' file plain
printf 'elan show terminal upstream differential passed (8 cases)\n'
