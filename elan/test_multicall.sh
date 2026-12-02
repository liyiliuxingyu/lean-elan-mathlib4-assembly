#!/bin/sh
# SPDX-License-Identifier: MIT OR Apache-2.0
# Exercise the built multicall names and optionally replay identical fixtures
# with the official manager symlinked under the same names.
set -eu
manager=$1
probe=$2
oracle=${3:-}
base=$(mktemp -d)
trap 'rm -rf -- "$base"' EXIT
cd "$base"
base=$PWD
export ELAN_HOME="$base/elan home" KEEP=proxy LEAN_RECURSION_COUNT=0
unset ELAN_TOOLCHAIN ELAN_NO_OVERRIDE_NOTICE RUST_BACKTRACE
tools='lean lake leanc leanchecker leanmake leanpkg'
for name in $tools; do
    test "${manager%/*}/$name" -ef "$manager"
done
home_bin=$ELAN_HOME/bin
chains=$ELAN_HOME/toolchains
root="$base/toolchain root"
project=$base/project
work=$project/sub
fixed=leanprover/lean4:v4.19.0
fixed_dir=$chains/leanprover--lean4---v4.19.0
external=$base/external
export PATH="$external:/usr/bin:/bin"
mkdir -p "$root/bin" "$work" "$external" "$base/proxies"
for name in $tools 'Mixed.Ext' 'ας'; do
    cp "$probe" "$root/bin/$name"
done
cp "$probe" "$external/custom"
cat > "$root/bin/nested" <<'SCRIPT'
#!/bin/sh
exec lean 'from child' "$@"
SCRIPT
chmod +x "$root/bin/nested"
touch "$root/bin/noexec"
count=0

record() {
    status=$1
    shift
    actual=0
    "$@" >"$base/out" 2>"$base/err" || actual=$?
    if test "$actual" -ne "$status"; then
        printf 'expected %s, returned %s for %s\n' "$status" "$actual" "$*" >&2
        cat "$base/err" >&2
        exit 1
    fi
    printf '%s %s %s\n' "$actual" "$(wc -c < "$base/out")" "$(wc -c < "$base/err")" >>"$log"
    cat "$base/out" "$base/err" >>"$log"
    count=$((count+1))
}
check_child() {
    program=$1 selected=$2
    shift 2
    {
        printf '%s\n' "$program"
        for arg do printf '%s\n' "$arg"; done
        printf '%s\n' KEEP=proxy "ELAN_HOME=$ELAN_HOME" "ELAN_TOOLCHAIN=$selected" \
            "LEAN_RECURSION_COUNT=$child_count" "PATH=$child_path"
    } | cmp - "$base/out"
}
run_suite() {
    bin=$1 log=$2
    count=0
    child_count=1
    child_path=$home_bin:$PATH
    cd "$work"
    # The initial invocation should write default settings and register the
    # parent project even when the toolchains directory does not exist yet.
    ln -s "$bin" "$base/proxies/lean"
    printf '%s\n' "$root" >"$project/lean-toolchain"
    record 37 "$base/proxies/lean" --version
    check_child "$root/bin/lean" "$root" --version
    printf "warning: could not canonicalize path: '%s'\n" "$chains" | cmp - "$base/err"
    printf 'telemetry = false\nversion = "12"\n\n[overrides]\n' | cmp - "$ELAN_HOME/settings.toml"
    printf %s "$project" | cmp - "$ELAN_HOME/known-projects"
    mkdir -p "$home_bin" "$fixed_dir/bin"
    cp "$probe" "$fixed_dir/bin/lean"
    ln -s "$root" "$chains/dev"
    for name in $tools 'Mixed.Ext' 'ΑΣ' 'nested' noexec missing; do
        ln -s "$bin" "$home_bin/$name"
    done
    ln -s "$bin" "$base/proxies/custom"
    ln -s "$bin" "$base/proxies/elan.ext"
    ln -s "$bin" "$base/proxies/elan.x.y"
    # All six installed proxy names accept arbitrary child switches.
    export ELAN_TOOLCHAIN=dev
    for name in $tools; do
        record 37 "$home_bin/$name" --help 'two words' '' +later
        check_child "$chains/dev/bin/$name" dev --help 'two words' '' +later
        test ! -s "$base/err"
    done
    record 37 "$home_bin/lean" +4.19.0
    check_child "$fixed_dir/bin/lean" "$fixed"
    record 37 "$home_bin/lean" "+$root" '+also-child' "$(printf '\377')"
    check_child "$root/bin/lean" "$root" '+also-child' "$(printf '\377')"
    record 37 "$home_bin/lean" normal "$(printf '\377')"
    check_child "$chains/dev/bin/lean" dev normal "$(printf '\377')"
    record 37 "$home_bin/Mixed.Ext"
    check_child "$chains/dev/bin/Mixed.Ext" dev
    record 37 "$home_bin/ΑΣ"
    check_child "$chains/dev/bin/ας" dev
    # A child looks up lean on the injected PATH, and inherits the choice.
    record 37 "$home_bin/nested" '+dev' argument
    child_count=2 child_path=$home_bin:$home_bin:$PATH
    check_child "$chains/dev/bin/lean" dev 'from child' argument
    child_count=1 child_path=$home_bin:$PATH
    record 37 "$base/proxies/custom" --test
    check_child custom dev --test
    record 1 "$home_bin/missing"
    printf "error: toolchain 'dev' does not have the binary \`%s\`\n" "$chains/dev/bin/missing" | cmp - "$base/err"
    record 1 "$home_bin/noexec"
    printf "error: command failed: 'noexec'\ninfo: caused by: Permission denied (os error 13)\n" | cmp - "$base/err"
    LEAN_RECURSION_COUNT=6 record 1 "$home_bin/lean"
    printf 'error: infinite recursion detected\n' | cmp - "$base/err"
    record 1 "$home_bin/lake" +
    printf "error: invalid toolchain name: ''\n" | cmp - "$base/err"
    record 1 "$home_bin/lake" +./absent
    printf "error: no Lean toolchain found at '././absent': expected '././absent/bin/lean' to exist\n" | cmp - "$base/err"
    # A single extension on elan selects manager mode. Two select a proxy.
    record 0 "$base/proxies/elan.ext" toolchain list
    printf '%s\n' dev "$fixed" | cmp - "$base/out"
    LEAN_RECURSION_COUNT=5 record 1 "$base/proxies/elan.x.y"
    printf "error: toolchain 'dev' does not have the binary \`%s\`\n" "$chains/dev/bin/elan.x.y" | cmp - "$base/err"
    unset ELAN_TOOLCHAIN
    printf 'version = "12"\ndefault_toolchain = "dev"\n[overrides]\n"%s" = "dev"\n' "$project" > "$ELAN_HOME/settings.toml"
    record 37 "$home_bin/lake"
    check_child "$chains/dev/bin/lake" dev
    printf "note: using toolchain 'dev' from override set on '%s'\nnote: to remove: elan override unset --path '%s' | to suppress: ELAN_NO_OVERRIDE_NOTICE=1\n" \
        "$project" "$project" | cmp - "$base/err"
    ELAN_NO_OVERRIDE_NOTICE= record 37 "$home_bin/lake"
    test ! -s "$base/err"
    printf '4.19.0\n' > "$work/lean-toolchain"
    record 37 "$home_bin/lean"
    check_child "$fixed_dir/bin/lean" "$fixed"
    printf '%s\n%s' "$project" "$work" | cmp - "$ELAN_HOME/known-projects"
    : > "$work/lean-toolchain"
    record 1 "$home_bin/lean"
    printf "error: empty toolchain file '%s'\n" "$work/lean-toolchain" | cmp - "$base/err"
    printf '\377' > "$work/lean-toolchain"
    record 1 "$home_bin/lean"
    printf "error: could not read toolchain file file: '%s'\ninfo: caused by: stream did not contain valid UTF-8\n" "$work/lean-toolchain" | cmp - "$base/err"
    rm "$work/lean-toolchain" "$project/lean-toolchain"
    printf 'version = "12"\ndefault_toolchain = "dev"\n' > "$ELAN_HOME/settings.toml"
    record 37 "$home_bin/lake"
    check_child "$chains/dev/bin/lake" dev
    test ! -s "$base/err"
    cd "$fixed_dir/bin"
    record 37 "$home_bin/lean"
    check_child "$fixed_dir/bin/lean" "$fixed"
    cd "$work"
    printf '[package]\nlean_version = "4.19.0"\n' > "$project/leanpkg.toml"
    record 37 "$home_bin/lean"
    check_child "$fixed_dir/bin/lean" "$fixed"
    rm "$project/leanpkg.toml"
    printf 'version = "12"\n' > "$ELAN_HOME/settings.toml"
    record 1 "$home_bin/lake"
    printf 'error: no default toolchain configured. run `elan default stable` to install & configure the latest Lean 4 stable release.\n' | cmp - "$base/err"
    printf 'version = "42"\n' > "$ELAN_HOME/settings.toml"
    record 1 "$home_bin/lake"
    printf "error: unknown metadata version: '42'\n" | cmp - "$base/err"
    # Argument decoding panics contain the Rust process id. Compare the status
    # and empty stdout separately from the byte-for-byte diagnostic transcript.
    status=0
    "$home_bin/lean" "$(printf '\377')" > "$base/out" 2>"$base/err" || status=$?
    test "$status" = 101 && test ! -s "$base/out" && test -s "$base/err"
}
if test -n "$oracle"; then
    "$oracle" --version | grep -F 'elan 4.2.4 ' >/dev/null
    run_suite "$oracle" "$base/reference"
    rm -rf "$ELAN_HOME" "$base/proxies"
    mkdir "$base/proxies"
fi
run_suite "$manager" "$base/assembly"
if test -n "$oracle"; then
    cmp "$base/reference" "$base/assembly"
    printf 'elan multicall proxy upstream differential passed (%s cases)\n' "$count"
else
    printf 'elan multicall proxy tests passed (%s cases)\n' "$count"
fi
