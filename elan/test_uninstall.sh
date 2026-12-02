#!/bin/sh
# SPDX-License-Identifier: MIT OR Apache-2.0
# Elan 4.2.4 uninstall. All operands live inside this private fixture.
set -eu
manager=$1
oracle=${2:-}
base=$(mktemp -d)
trap 'chmod -R u+rwx -- "$base" 2>/dev/null || :; rm -rf -- "$base"' EXIT
cd "$base"
base=$(pwd -P)
export LC_ALL=C HOME="$base/user" ELAN_HOME="$base/Elan home" LEAN_RECURSION_COUNT=0
unset ELAN_TOOLCHAIN RUST_BACKTRACE
tc="$ELAN_HOME/toolchains"
outside="$base/external compiler"
mkdir -p "$HOME" "$outside/bin" "$outside/lib/nested" "$base/work"
printf 'keep this compiler\n' > "$outside/bin/lean"
printf 'keep this library\n' > "$outside/lib/nested/data"
cd "$base/work"

# Check status, streams, filesystem types and link destinations after each run.
# Include configuration byte comparisons and separate external-file sentinels.
invoke() {
    want=$1
    shift
    n=$((n+1))
    actual=0
    if test -n "${fd_limit:-}"; then
        (ulimit -n "$fd_limit"; exec "$bin" "$@") > "$base/out" 2>"$base/err" || actual=$?
    else
        "$bin" "$@" > "$base/out" 2>"$base/err" || actual=$?
    fi
    if test "$actual" != "$want"; then
        printf 'uninstall case %s returned %s, expected %s\n' "$n" "$actual" "$want" >&2
        cat "$base/err" >&2
        exit 1
    fi
    {
        printf 'case %s status %s\n' "$n" "$actual"
        for stream in "$base/out" "$base/err"; do wc -c < "$stream"; cat "$stream"; done
        if test -d "$ELAN_HOME"; then
            (cd "$ELAN_HOME" && find . -printf '%y %P -> %l\n' | sort)
        fi
    } >> "$record"
    printf 'keep this compiler\n' | cmp - "$outside/bin/lean"
    printf 'keep this library\n' | cmp - "$outside/lib/nested/data"
    if test -f "$base/settings"; then
        cmp "$base/settings" "$ELAN_HOME/settings.toml"
        cmp "$base/projects" "$ELAN_HOME/known-projects"
    fi
}
notice_removed() {
    printf "info: uninstalling toolchain '%s'\ninfo: toolchain '%s' uninstalled\n" "$1" "$1"
}
notice_missing() {
    printf "info: no toolchain installed for '%s'\n" "$1"
}
expect_failure() {
    test ! -s "$base/out"
    printf '%s\n' "$1" | cmp - "$base/err"
}
release=leanprover/lean4:v4.19.0
slot="$tc/leanprover--lean4---v4.19.0"
suite() {
    bin=$1 record=$2 n=0
    for cmd in uninstall 'toolchain uninstall' 'toolchain remove'; do
        # Each fixed spelling is intentionally split into command words.
        invoke 0 $cmd --help
        grep -Fx '    -h, --help    Prints help information' "$base/out" >/dev/null
        test ! -s "$base/err"
        invoke 1 $cmd
        grep -Fx '    <toolchain>...' "$base/err" >/dev/null
        invoke 1 $cmd --unknown=value
        grep -F "Found argument '--unknown'" "$base/err" >/dev/null
    done
    test ! -e "$ELAN_HOME"
    invoke 0 toolchain uninstall 4.19.0
    notice_missing "$release" | cmp - "$base/err"
    test -d "$ELAN_HOME" && test ! -e "$tc" && test ! -e "$ELAN_HOME/settings.toml"
    mkdir "$tc"
    printf 'unreadable as TOML but preserved verbatim\n' > "$base/settings"
    printf '%s' "$base/some project" > "$base/projects"
    cp "$base/settings" "$ELAN_HOME/settings.toml"
    cp "$base/projects" "$ELAN_HOME/known-projects"

    ln -s "$outside" "$tc/dev"
    invoke 1 uninstall dev -x
    test -L "$tc/dev"
    invoke 0 toolchain remove dev dev
    { notice_removed dev; notice_missing leanprover/lean4:dev; } | cmp - "$base/err"
    test ! -L "$tc/dev"
    ln -s "$outside/bin/lean" "$tc/filelink"
    ln -s missing "$tc/broken"
    ln -s self "$tc/self"
    invoke 0 uninstall filelink broken self
    { notice_removed filelink; notice_removed broken; notice_removed self; } | cmp - "$base/err"
    ln -s "$outside" "$tc/-linked"
    invoke 0 toolchain uninstall -- -linked -other
    { notice_removed -linked; notice_missing leanprover/lean4:-other; } | cmp - "$base/err"
    ln -s "$outside" "$tc/dev"
    ln -s "$outside" "$tc/keep"
    invoke 1 uninstall dev 'bad name' keep
    { notice_removed dev; printf "error: invalid toolchain name: 'bad name'\n"; } | cmp - "$base/err"
    test ! -L "$tc/dev" && test -L "$tc/keep"

    for operand in "$outside" '../external compiler'; do
        invoke 1 toolchain remove "$operand"
        expect_failure 'error: cannot remove a path toolchain, remove the directory manually instead'
    done
    invoke 1 toolchain remove ./missing
    expect_failure "error: no Lean toolchain found at '././missing': expected '././missing/bin/lean' to exist"
    ln -s "$outside" ./keep
    invoke 1 toolchain remove keep
    expect_failure 'error: cannot remove a path toolchain, remove the directory manually instead'
    test -L "$tc/keep"
    rm ./keep

    ln -s "$outside" "$tc/stable"
    invoke 0 uninstall other/origin:stable
    notice_removed stable | cmp - "$base/err"
    mkdir -p "$tc/dev/data"
    printf 'keep ordinary unencoded directory\n' > "$tc/dev/data/file"
    invoke 0 uninstall dev
    notice_missing leanprover/lean4:dev | cmp - "$base/err"
    test -f "$tc/dev/data/file"
    printf 'top-level ordinary file\n' > "$slot"
    invoke 0 uninstall "$release"
    notice_missing "$release" | cmp - "$base/err"
    printf 'top-level ordinary file\n' | cmp - "$slot"
    rm "$slot"
    mkfifo "$slot"
    invoke 0 toolchain uninstall 4.19.0
    notice_missing "$release" | cmp - "$base/err"
    test -p "$slot" && rm "$slot"

    # A complete release tree, more dentries than one buffer, arbitrary Linux
    # filename bytes, hard links and symlinks to other trees (also a cycle).
    mkdir -p "$slot/lib/lean/Init" "$slot/bin" "$slot/share"
    ln "$outside/bin/lean" "$slot/bin/lean"
    ln -s "$outside" "$slot/lib/lean/external"
    ln -s ../.. "$slot/lib/lean/loop"
    ln -s missing "$slot/share/dangling"
    : > "$slot/share/$(printf '\377')"
    i=0
    while test "$i" -lt 420; do : > "$slot/lib/lean/Init/file-$i"; i=$((i+1)); done
    (
        cd "$slot/share"
        # The descendants' combined pathname exceeds Linux PATH_MAX. Work
        # one directory at a time, as extracted packages and the manager can.
        component=directory-012345678901234567890123456789012345678901234567890123456789
        i=0
        while test "$i" -lt 61; do mkdir "$component"; cd -P "$component"; i=$((i+1)); done
        printf data > leaf
    )
    invoke 0 toolchain remove 4.19.0
    notice_removed "$release" | cmp - "$base/err"
    test ! -e "$slot" && test -L "$tc/keep"
    ln -s "$outside" "$slot"
    invoke 0 uninstall "$release"
    notice_removed "$release" | cmp - "$base/err"
    test ! -L "$slot"

    # A distribution tag can also be resolved from an alternate origin.
    mkdir "$tc/user--repo---v5"
    invoke 0 toolchain remove user/repo:5
    notice_removed user/repo:v5 | cmp - "$base/err"

    # The entry can still be inspected with no spare file descriptors. A link
    # is removable; a directory needs a descriptor and reports EMFILE.
    ln -s "$outside" "$tc/last-fd"
    fd_limit=3
    invoke 0 uninstall last-fd
    notice_removed last-fd | cmp - "$base/err"
    mkdir "$slot"
    invoke 1 uninstall 4.19.0
    grep -Fx 'info: caused by: No file descriptors available (os error 24)' "$base/err" >/dev/null
    test -d "$slot"
    unset fd_limit
    rmdir "$slot"

    if test "$(id -u)" -ne 0; then
        mkdir -p "$slot/readonly"
        : > "$slot/readonly/file"
        chmod 555 "$slot/readonly"
        invoke 1 uninstall 4.19.0
        { printf "info: uninstalling toolchain '%s'\n" "$release"
          printf "error: could not remove 'install' directory: '%s'\n" "$slot"
          printf '%s\n' 'info: caused by: Permission denied (os error 13)'; } | cmp - "$base/err"
        test -f "$slot/readonly/file"
        chmod 755 "$slot/readonly"
        invoke 0 uninstall 4.19.0
        notice_removed "$release" | cmp - "$base/err"
        ln -s "$outside" "$tc/denied"
        chmod 555 "$tc"
        invoke 1 uninstall denied
        test -L "$tc/denied"
        chmod 755 "$tc"
    fi
    test ! -s "$base/out"
    printf '%s\n' "$n" > "$base/count"
}
if test -n "$oracle"; then
    "$oracle" --version | grep '^elan 4\.2\.4 ' >/dev/null
    suite "$oracle" "$base/expected"
    mv "$ELAN_HOME" "$base/reference-home"
    rm "$base/settings" "$base/projects"
fi
suite "$manager" "$base/actual"
if test -n "$oracle"; then cmp "$base/expected" "$base/actual"; fi

# Opening an installed FIFO to read it could wait indefinitely. Unlink it
# as a directory entry. A nested symlink to a FIFO likewise remains a leaf.
mkdir "$slot"
mkfifo "$slot/fifo" "$outside/fifo"
ln -s "$outside/fifo" "$slot/pipe-link"
timeout 3s "$manager" uninstall 4.19.0 > "$base/out" 2> "$base/err"
notice_removed "$release" | cmp - "$base/err"
test ! -e "$slot" && test -p "$outside/fifo"
printf 'elan uninstall tests passed (%s cases plus FIFO removal)\n' "$(cat "$base/count")"
