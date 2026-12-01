#!/bin/sh
# SPDX-License-Identifier: MIT OR Apache-2.0
# Real manager invocations with installed fake compilers; no remote resolution.
set -eu
manager=$1
oracle=${2:-}
base=$(mktemp -d)
trap 'rm -rf -- "$base"' EXIT
cd "$base"
base=$(pwd -P)
home="$base/elan home"
settings="$home/settings.toml"
project="$base/project"
nested="$project/nested"
tc="$home/toolchains"
root="$base/compiler root"
remote=leanprover/lean4:v4.19.0
installed="$tc/leanprover--lean4---v4.19.0"
mkdir -p "$nested" "$root/bin" "$base/user"
export ELAN_HOME="$home" HOME="$base/user" LEAN_RECURSION_COUNT=0
unset ELAN_TOOLCHAIN RUST_BACKTRACE ELAN_NO_OVERRIDE_NOTICE
export TERM=dumb
printf 'private parent input\n' > "$base/input"

# Validate the version child's single argument, EOF on stdin, inherited env,
# and working directory before responding. stderr never belongs in show output.
cat > "$base/probe" <<'PROBE'
#!/bin/sh
test "$#" = 1 && test "$1" = --version || exit 28
IFS= read -r value && exit 29
test "$LEAN_RECURSION_COUNT" = 0 || exit 30
test "${ELAN_TOOLCHAIN-unset}" = "$WANT_SHOW_ENV" || exit 31
test "$(pwd -P)" = "$WANT_SHOW_DIR" || exit 32
printf 'private compiler diagnostic\n' >&2
case "$SHOW_REPLY" in
    text) printf 'Lean fixture 4.19\nextra version metadata\n' ;;
    crlf) printf ' \tVersion with spaces  \r\r\nsecond line\n' ;;
    no_newline) printf 'single line\r' ;;
    no_output) : ;;
    empty_first) printf '\nsecond line\n' ;;
    invalid_first) printf '\377bad bytes\n' ;;
    invalid_later) printf 'valid first line\n\377' ;;
    nonzero) printf 'version output on failure\n'; exit 12 ;;
    *) exit 33 ;;
esac
PROBE
chmod +x "$base/probe"

# Build explicit expected bytes and, where requested, compare complete runs
# (status, both streams, settings, project-registry side effects) to upstream.
record() {
    expected_rc=$1
    shift
    WANT_SHOW_ENV=${ELAN_TOOLCHAIN-unset}
    WANT_SHOW_DIR=$(pwd -P)
    export WANT_SHOW_ENV WANT_SHOW_DIR
    actual_rc=0
    "$bin" show "$@" < "$base/input" > "$base/out" 2> "$base/err" || actual_rc=$?
    if test "$expected_rc" -ne "$actual_rc"; then
        printf 'case %s: show returned %s; expected %s\n' "$((n+1))" "$actual_rc" "$expected_rc" >&2
        cat "$base/err" >&2
        exit 1
    fi
    n=$((n+1))
    printf '%s\n' "$actual_rc" >> "$log"
    for f in "$base/out" "$base/err" "$settings" "$home/known-projects"; do
        if test -f "$f"; then
            wc -c < "$f" >> "$log"
            cat "$f" >> "$log"
        else
            printf '%s\n' absent >> "$log"
        fi
    done
}

# list_a and list_b are the installed rows, only present with multiple entries.
screen() {
    {
        if test -n "$list_a"; then
            printf 'installed toolchains\n--------------------\n\n%s\n%s\n\n' "$list_a" "$list_b"
            printf 'active toolchain\n----------------\n\n'
        fi
        printf '%s\n' "$@"
        if test -n "$list_a"; then printf '\n'; fi
    } > "$base/expected"
    cmp "$base/expected" "$base/out"
}
show_ok() {
    record 0
    screen "$@"
    test ! -s "$base/err"
}
set_default() {
    printf 'version = "12"\ndefault_toolchain = "%s"\n[overrides]\n' "$1" > "$settings"
}

suite() {
    bin=$1
    log=$2
    n=0
    cd "$nested"
    unset ELAN_TOOLCHAIN
    export SHOW_REPLY=text
    list_a=
    list_b=
    cp "$base/probe" "$root/bin/lean"

    for option in -h --help; do
        record 0 "$option"
        grep -Fx 'Show the active and installed toolchains' "$base/out" >/dev/null
        grep -Fx '    elan show' "$base/out" >/dev/null
        test ! -s "$base/err"
        test ! -e "$home"
    done
    record 1 extra
    test ! -s "$base/out"
    grep -F "Found argument 'extra'" "$base/err" >/dev/null
    test ! -e "$home"

    # With no installed directory, the manager warns once per cwd ancestor.
    record 0
    screen 'no active toolchain'
    (
        dir=$(pwd -P)
        while :; do
            printf "warning: could not canonicalize path: '%s'\n" "$tc"
            test "$dir" != / || break
            dir=${dir%/*}
            test -n "$dir" || dir=/
        done
    ) | cmp - "$base/err"
    printf 'telemetry = false\nversion = "12"\n\n[overrides]\n' | cmp - "$settings"
    test ! -e "$home/known-projects"
    mkdir "$tc"
    show_ok 'no active toolchain'
    ln -s "$root" "$tc/dev"
    show_ok 'no active toolchain'
    set_default dev
    show_ok 'dev (default)' 'Lean fixture 4.19'
    export ELAN_TOOLCHAIN=dev
    show_ok 'dev (environment override by ELAN_TOOLCHAIN)' 'Lean fixture 4.19'
    unset ELAN_TOOLCHAIN

    # Cover each lean_version result from an installed toolchain. First-line
    # reads preserve whitespace and discard trailing LF and CR bytes only.
    export SHOW_REPLY=crlf
    show_ok 'dev (default)' "$(printf ' \tVersion with spaces  ')"
    export SHOW_REPLY=no_newline
    show_ok 'dev (default)' 'single line'
    export SHOW_REPLY=no_output
    show_ok 'dev (default)' ''
    export SHOW_REPLY=empty_first
    show_ok 'dev (default)' ''
    export SHOW_REPLY=invalid_first
    show_ok 'dev (default)' '(error reading lean version)'
    export SHOW_REPLY=invalid_later
    show_ok 'dev (default)' 'valid first line'
    export SHOW_REPLY=nonzero
    show_ok 'dev (default)' '(error reading lean version)'
    chmod a-x "$root/bin/lean"
    show_ok 'dev (default)' '(error reading lean version)'
    rm -f "$root/bin/lean"
    show_ok 'dev (default)' '(lean does not exist)'
    cp "$base/probe" "$root/bin/lean"
    export SHOW_REPLY=text
    set_default 4.88.0
    show_ok "leanprover/lean4:v4.88.0 (resolved from default '4.88.0')" '(toolchain will be installed on first use)'

    # Linked rows have a path; remote rows can be unmarked, exact defaults,
    # or resolved from shorthand. Header and blank-line bytes are significant.
    mkdir -p "$installed/bin"
    cp "$base/probe" "$installed/bin/lean"
    list_a="dev (linked to local path $root)"
    list_b="$remote"
    printf 'version = "12"\n[overrides]\n' > "$settings"
    show_ok 'no active toolchain'
    set_default dev
    show_ok 'dev (default)' 'Lean fixture 4.19'
    set_default 4.19.0
    list_b="$remote (resolved from default '4.19.0')"
    show_ok "$list_b" 'Lean fixture 4.19'
    set_default "$remote"
    list_b="$remote (default)"
    show_ok "$list_b" 'Lean fixture 4.19'

    # Only lean-toolchain adds a GC root. Reasons are attached to the active
    # row; the installed section still labels the globally configured default.
    printf '[package]\nlean_version = "dev"\n' > "$project/leanpkg.toml"
    show_ok "dev (overridden by '$project/leanpkg.toml')" 'Lean fixture 4.19'
    test ! -e "$home/known-projects"
    printf '%s\n' dev > "$project/lean-toolchain"
    show_ok "dev (overridden by '$project/lean-toolchain')" 'Lean fixture 4.19'
    printf %s "$project" | cmp - "$home/known-projects"
    printf '"%s" = "%s"\n' "$project" "$remote" >> "$settings"
    show_ok "$remote (directory override for '$project')" 'Lean fixture 4.19'
    export ELAN_TOOLCHAIN=dev
    show_ok 'dev (environment override by ELAN_TOOLCHAIN)' 'Lean fixture 4.19'
    export ELAN_TOOLCHAIN='bad name'
    show_ok "(error: invalid toolchain name: 'bad name')"
    unset ELAN_TOOLCHAIN
    rm "$project/leanpkg.toml" "$project/lean-toolchain"
    cd "$installed/bin"
    show_ok "$remote (override because inside toolchain directory '$installed')" 'Lean fixture 4.19'
    cd "$nested"

    mkdir "$tc/illegal name"
    record 1
    test ! -s "$base/out"
    printf "error: invalid toolchain name: 'illegal name'\n" | cmp - "$base/err"
    rmdir "$tc/illegal name"

    printf 'default_toolchain = "dev"\n' > "$settings"
    record 1
    test ! -s "$base/out"
    printf "error: missing key: 'version'\n" | cmp - "$base/err"
    printf 'version = "17"\n' > "$settings"
    record 1
    test ! -s "$base/out"
    printf "error: unknown metadata version: '17'\n" | cmp - "$base/err"
    printf '\377' > "$settings"
    record 1
    test ! -s "$base/out"
    printf "error: could not read settings file: '%s'\ninfo: caused by: stream did not contain valid UTF-8\n" "$settings" | cmp - "$base/err"
    printf '%s\n' "$n" > "$base/count"
}
if test -n "$oracle"; then
    "$oracle" --version | grep -F 'elan 4.2.4 ' >/dev/null
    suite "$oracle" "$base/reference.log"
    mv "$home" "$base/reference home"
fi
suite "$manager" "$base/assembly.log"
if test -n "$oracle"; then cmp "$base/reference.log" "$base/assembly.log"; fi
printf 'elan show tests passed (%s cases)\n' "$(cat "$base/count")"
