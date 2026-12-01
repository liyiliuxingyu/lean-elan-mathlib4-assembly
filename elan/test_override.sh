#!/bin/sh
# SPDX-License-Identifier: MIT OR Apache-2.0
set -eu
manager=$1
oracle=${2:-}
base=$(mktemp -d)
trap 'rm -rf -- "$base"' EXIT
cd "$base"
base=$PWD
home="$base/elan home"
settings="$home/settings.toml"
project="$base/project"
child="$project/nested"
compiler="$base/compiler root"
mkdir -p "$child" "$compiler/bin" "$base/user"
touch "$compiler/bin/lean" "$base/file"
ln -s "$project" "$base/alias"
ln -s "$base/missing-target" "$base/dangling"
export ELAN_HOME="$home" HOME="$base/user" LEAN_RECURSION_COUNT=0
unset ELAN_TOOLCHAIN ELAN_NO_OVERRIDE_NOTICE RUST_BACKTRACE
header="$base/header"

# Each stage checks stdout and stderr independently, and snapshots the settings
# bytes so a differential covers writes made even by nominally read-only commands.
record() {
    wanted=$1
    shift
    rc=0
    "$bin" "$@" > "$base/out" 2> "$base/err" || rc=$?
    if test "$rc" -ne "$wanted"; then
        printf 'unexpected exit %s for %s (expected %s)\n' "$rc" "$*" "$wanted" >&2
        cat "$base/err" >&2
        exit 1
    fi
    n=$((n+1))
    printf '%s\n' "$rc" >> "$log"
    for f in "$base/out" "$base/err" "$settings"; do
        if test -f "$f"; then
            wc -c < "$f" >> "$log"
            cat "$f" >> "$log"
        else
            printf '%s\n' absent >> "$log"
        fi
    done
}

state_is() {
    cat "$header" > "$base/expected"
    for line do printf '%s\n' "$line" >> "$base/expected"; done
    cmp "$settings" "$base/expected"
}

set_ok() {
    verb=$1
    input=$2
    resolved=$3
    record 0 override "$verb" "$input"
    test ! -s "$base/out"
    printf "info: override toolchain for '%s' set to '%s'\n" "$PWD" "$resolved" | cmp - "$base/err"
}

removed() {
    display=$1
    shift
    record 0 override "$@"
    test ! -s "$base/out"
    printf "info: override toolchain for '%s' removed\n" "$display" | cmp - "$base/err"
}

# Rust's width for the path column counts Unicode scalars, not bytes or columns.
list_line() {
    value=$1
    name=$2
    length=$(printf '%s' "$value" | LC_ALL=C.UTF-8 wc -m)
    spaces=$((40-length))
    printf %s "$value"
    if test "$spaces" -gt 0; then printf '%*s' "$spaces" ''; fi
    printf '\t%s\n' "$name"
}

suite() {
    bin=$1
    log=$2
    n=0
    cd "$project"
    printf 'telemetry = false\nversion = "12"\n\n[overrides]\n' > "$header"
    record 0 override list
    printf 'no overrides\n' | cmp - "$base/out"
    test ! -s "$base/err"
    state_is
    test ! -e "$home/toolchains"

    record 0 override unset
    test ! -s "$base/out"
    printf "info: no override toolchain for '%s'\n%s\n" "$project" \
        'info: you may use `--path <path>` option to remove override toolchain for a specific path' | cmp - "$base/err"
    record 0 override unset --path nonexistent
    printf "info: no override toolchain for 'nonexistent'\n" | cmp - "$base/err"
    record 0 override unset --nonexistent
    printf 'info: no nonexistent paths detected\n' | cmp - "$base/err"

    # Populate metadata once; every mutation must carry existing fields forward.
    printf 'default_toolchain = "my-default"\ntelemetry = true\nversion = "2"\n\n[overrides]\n' > "$header"
    cp "$header" "$settings"
    pinned='leanprover/lean4:v4.19.0'
    set_ok set 4.19.0 "$pinned"
    state_is "\"$project\" = \"$pinned\""
    test ! -e "$home/toolchains"
    set_ok add nightly-2025-03-14 'leanprover/lean4-nightly:nightly-2025-03-14'
    state_is "\"$project\" = \"leanprover/lean4-nightly:nightly-2025-03-14\""
    mkdir -p "$home/toolchains"
    ln -s "$compiler" "$home/toolchains/dev"
    set_ok add dev dev
    state_is "\"$project\" = \"dev\""
    cd "$child"
    record 0 which lean
    printf '%s/toolchains/dev/bin/lean\n' "$home" | cmp - "$base/out"
    test ! -s "$base/err"
    set_ok set "$compiler" "$compiler"
    state_is "\"$project\" = \"dev\"" "\"$child\" = \"$compiler\""
    record 0 override list
    { list_line "$project" dev; list_line "$child" "$compiler"; } | cmp - "$base/out"
    test ! -s "$base/err"

    # An existing relative symlink resolves to its physical directory. The
    # notification preserves the user's path argument, including its spelling.
    removed '../../alias' unset --path '../../alias'
    state_is "\"$child\" = \"$compiler\""
    removed "$child" remove
    state_is
    cd "$project"

    # Seed deliberately unsorted hand-written settings. Existing/nonexisting
    # dirs, a regular file, dangling symlink, and a short Unicode key exercise
    # sorting, the 40-scalar column, warning stream, and batch deletion order.
    {
        cat "$header"
        printf '"%s" = "%s"\n' "$project" dev 'λ' short "$base/missing" x \
            "$base/file" file "$base/dangling" dangling "$base/alias" alias
    } > "$settings"
    cp "$settings" "$base/before"
    record 0 override list
    {
        list_line "$base/alias" alias
        list_line "$base/dangling (not a directory)" dangling
        list_line "$base/file (not a directory)" file
        list_line "$base/missing (not a directory)" x
        list_line "$project" dev
        list_line 'λ (not a directory)' short
        printf '\n'
    } | cmp - "$base/out"
    printf '%s\n' 'info: you may remove overrides for non-existent directories with' \
        '`elan override unset --nonexistent`' | cmp - "$base/err"
    cmp "$settings" "$base/before"
    # A nonexistent --path stays lexical, so a different spelling misses.
    record 0 override remove --path=./λ
    printf "info: no override toolchain for './λ'\n" | cmp - "$base/err"
    # --nonexistent takes precedence when --path appears in the same command.
    record 0 override unset --path "$project" --nonexistent
    test ! -s "$base/out"
    printf "info: override toolchain for '%s' removed\n" "$base/dangling" "$base/file" \
        "$base/missing" 'λ' | cmp - "$base/err"
    state_is "\"$base/alias\" = \"alias\"" "\"$project\" = \"dev\""
    record 0 override remove --nonexistent
    printf 'info: no nonexistent paths detected\n' | cmp - "$base/err"
    removed "$project" unset --path="$project"
    state_is "\"$base/alias\" = \"alias\""

    # Toolchain validation must finish before the override database is changed.
    cp "$settings" "$base/before"
    record 1 override set 'bad/name'
    printf "error: invalid toolchain name: 'bad/name'\n" | cmp - "$base/err"
    cmp "$settings" "$base/before"
    # The fixed manager subcommands reject invalid CLI shapes. Keep parser
    # wording out of this comparison; matching statuses and unchanged state
    # are sufficient for unsupported Clap diagnostics.
    for bad in missing-toolchain set-path missing-path positional-list; do
        case "$bad" in
            missing-toolchain) set -- set ;;
            set-path) set -- set --path "$project" dev ;;
            missing-path) set -- unset --path ;;
            positional-list) set -- list arg ;;
        esac
        rc=0
        "$bin" override "$@" > "$base/out" 2> "$base/err" || rc=$?
        test "$rc" -eq 1 && test ! -s "$base/out" && test -s "$base/err"
        cmp "$settings" "$base/before"
        n=$((n+1))
    done
    printf '%s\n' "$n" > "$base/count"
}
if test -n "$oracle"; then
    "$oracle" --version | grep -F 'elan 4.2.4 ' >/dev/null
    suite "$oracle" "$base/ref.log"
    mv "$home" "$base/reference home"
fi
suite "$manager" "$base/assembly.log"
if test -n "$oracle"; then cmp "$base/ref.log" "$base/assembly.log"; fi
# All override writers and the default command share a directory lock. Each
# child should publish its own key without undoing a concurrent edit.
mkdir "$base/race"
pids=
for name in one two three four five six seven eight; do
    mkdir "$base/race/$name"
    (cd "$base/race/$name" && "$manager" override set "$pinned") > "$base/log.$name" 2>&1 &
    pids="$pids $!"
done
"$manager" default during-overrides > "$base/default.log" 2>&1 &
pids="$pids $!"
for pid in $pids; do wait "$pid"; done
grep -Fx 'default_toolchain = "during-overrides"' "$settings" >/dev/null
for name in one two three four five six seven eight; do
    grep -Fx "\"$base/race/$name\" = \"$pinned\"" "$settings" >/dev/null
done
if test "$(id -u)" -ne 0; then
    chmod 0444 "$settings"
    cp "$settings" "$base/readonly"
    "$manager" override list > "$base/out" 2> "$base/err"
    rc=0
    "$manager" override set dev > "$base/out" 2> "$base/err" || rc=$?
    test "$rc" = 1
    cmp "$settings" "$base/readonly"
    chmod 0644 "$settings"
fi
printf 'elan override tests passed (%s cases and concurrent updates)\n' "$(cat "$base/count")"
