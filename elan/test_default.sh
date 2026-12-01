#!/bin/sh
# SPDX-License-Identifier: MIT OR Apache-2.0
# Verify persisted settings, process output, and the next manager invocation.
set -eu
manager=$1
oracle=${2:-}
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
work=$PWD
export HOME="$work/user" LEAN_RECURSION_COUNT=0
unset ELAN_HOME ELAN_TOOLCHAIN ELAN_NO_OVERRIDE_NOTICE RUST_BACKTRACE
mkdir -p "$HOME" project "local build/bin"
touch "local build/bin/lean"
settings="$work/elan home/settings.toml"
cd "$work/project"

# Record lengths as well as bytes, so the oracle comparison checks stream boundaries.
record() {
    expected=$1
    shift
    status=0
    "$bin" "$@" > "$work/out" 2> "$work/err" || status=$?
    if test "$status" -ne "$expected"; then
        printf 'unexpected status %s (expected %s) for %s\n' "$status" "$expected" "$*" >&2
        cat "$work/err" >&2
        exit 1
    fi
    printf '%s %s %s\n' "$status" "$(wc -c < "$work/out")" "$(wc -c < "$work/err")" >> "$log"
    cat "$work/out" "$work/err" >> "$log"
    n=$((n+1))
}

state() {
    printf 'default_toolchain = "%s"\ntelemetry = %s\nversion = "%s"\n\n[overrides]\n' \
        "$spelling" "$telemetry" "$version"
    if test -f "$work/overrides"; then cat "$work/overrides"; fi
}

set_default() {
    name=$1
    spelling=$2
    shift 2
    record 0 default "$@" "$name"
    test ! -s "$work/out"
    printf "info: default toolchain set to '%s'\n" "$name" | cmp - "$work/err"
    state | cmp - "$settings"
}

same_state_error() {
    record 1 "$@"
    test ! -s "$work/out"
    test -s "$work/err"
    cmp "$work/original" "$settings"
}

suite() {
    bin=$1
    log=$2
    n=0
    export ELAN_HOME="$work/elan home" ELAN_TOOLCHAIN=some-other-toolchain
    cd "$work/project"
    rm -f "$work/overrides"
    telemetry=false
    version=12

    # No installed toolchain, metadata, channel resolution, or network needed.
    for name in stable nightly beta 4.19.0 leanprover/lean4:stable unresolved-release . ..; do
        set_default "$name" "$name"
    done
    test ! -e "$ELAN_HOME/toolchains"
    test ! -e "$ELAN_HOME/known-projects"
    set_default '--leading-dash' '--leading-dash' --
    set_default '../local build' '../local build'
    set_default "$work/local build" "$work/local build"

    # The relative string is preserved, and a later which resolves it from cwd.
    set_default '../local build' '../local build'
    unset ELAN_TOOLCHAIN
    mkdir -p "$ELAN_HOME/toolchains"
    record 0 which lean
    printf '%s\n' './../local build/bin/lean' | cmp - "$work/out"
    test ! -s "$work/err"
    ln -s "$work/local build" "$ELAN_HOME/toolchains/linked-dev"
    set_default linked-dev linked-dev
    record 0 which lean
    printf '%s/linked-dev/bin/lean\n' "$ELAN_HOME/toolchains" | cmp - "$work/out"
    test ! -s "$work/err"

    # Upstream rewrites TOML canonically, preserves telemetry/version, sorts
    # decoded override keys lexicographically, and only quotes non-bare keys.
    cat > "$settings" <<'TOML'
# an old metadata schema and intentionally unsorted paths
version = '2'
telemetry = true
default_toolchain = "previous"
[overrides]
z_no_quote-0 = "local"
'a.b' = 'leanprover/lean4:v4.19.0'
"/tmp/\u03B1" = "/compiler/stage2"
"/a path" = "older"
TOML
    cat > "$work/overrides" <<'TOML'
"/a path" = "older"
"/tmp/α" = "/compiler/stage2"
"a.b" = "leanprover/lean4:v4.19.0"
z_no_quote-0 = "local"
TOML
    version=2
    telemetry=true
    set_default nightly nightly
    set_default nightly nightly

    # Use real local toolchain roots so punctuation and controls pass validation.
    name=$(printf '%s' "tc 'quote' \"double\" \\ λ")
    mkdir -p "$name/bin"; touch "$name/bin/lean"
    set_default "$name" "tc 'quote' \\\"double\\\" \\\\ λ"
    name=$(printf 'line\nnext\ttab\bback\fform\rret\033esc\177end')
    mkdir -p "$name/bin"; touch "$name/bin/lean"
    set_default "$name" 'line\nnext\ttab\bback\fform\rret\u001Besc\u007Fend'

    cp "$settings" "$work/original"
    for name in 'bad/name' 'name with spaces' '' './absent'; do
        same_state_error default -- "$name"
    done
    same_state_error default
    same_state_error default --oops
    same_state_error default one too-many
    record 0 default --help
    grep -F 'elan default <toolchain>' "$work/out" >/dev/null
    cmp "$work/original" "$settings"

    # Rejected metadata is never silently replaced. Diagnostic details may
    # vary for unsupported TOML constructs; check status, stream and contents.
    for text in 'not TOML' 'version = "99"' 'version = "12"
[overrides]
"broken" = "bad/name"'; do
        printf '%s\n' "$text" > "$settings"
        cp "$settings" "$work/original"
        status=0
        "$bin" default stable > "$work/out" 2> "$work/err" || status=$?
        test "$status" = 1
        test ! -s "$work/out" && test -s "$work/err"
        cmp "$work/original" "$settings"
        n=$((n+1))
    done
    printf '%s\n' "$n" > "$work/count"
}

if test -n "$oracle"; then
    "$oracle" --version | grep -F 'elan 4.2.4 ' >/dev/null
    suite "$oracle" "$work/reference.log"
    mv "$ELAN_HOME" "$work/reference home"
fi
suite "$manager" "$work/assembly.log"
if test -n "$oracle"; then cmp "$work/reference.log" "$work/assembly.log"; fi

# Each writer replaces only the default. A racing pair may choose either
# name, but both calls must finish and telemetry/overrides must survive.
cat > "$settings" <<'TOML'
version = "2"
telemetry = true
[overrides]
"/keep" = "dev"
TOML
"$manager" default name-one > "$work/one.out" 2> "$work/one.err" & one=$!
"$manager" default name-two > "$work/two.out" 2> "$work/two.err" & two=$!
wait "$one"
wait "$two"
for name in name-one name-two; do
    printf 'default_toolchain = "%s"\ntelemetry = true\nversion = "2"\n\n[overrides]\n"/keep" = "dev"\n' \
        "$name" > "$work/expected.$name"
done
cmp -s "$settings" "$work/expected.name-one" || cmp "$settings" "$work/expected.name-two"
# Keep symlinked settings in place, including a dangling relative link on
# first use. Replacements retain mode and leave no temporary entry behind.
mv "$settings" "$work/stored"
mkdir "$work/data"
ln -s "../data/active" "$settings"
ln -s "metadata" "$work/data/active"
"$manager" default stable > "$work/out" 2> "$work/err"
test "$(readlink "$settings")" = "../data/active"
test "$(readlink "$work/data/active")" = metadata
test -f "$work/data/metadata"
cp "$work/stored" "$work/data/metadata"
chmod 0640 "$work/data/metadata"
"$manager" default name-two > "$work/out" 2> "$work/err"
cmp "$work/data/metadata" "$work/expected.name-two"
test "$(stat -c '%a' "$work/data/metadata")" = 640
test -z "$(find "$work/data" -name '.elan-settings-*' -print)"
# Check user xattrs on filesystems that support them, even if POSIX ACLs
# are unavailable. The normal test suite also runs without Python.
if command -v python3 >/dev/null 2>&1; then
    python3 - "$manager" "$settings" <<'PYTEST'
import errno
import os
import subprocess
import sys

manager, settings = sys.argv[1:]
try:
    os.setxattr(settings, 'user.elan-test', b'old metadata')
except OSError as exc:
    if exc.errno not in (errno.ENOTSUP, errno.EPERM, errno.EACCES):
        raise
else:
    with open(os.devnull, 'w') as quiet:
        subprocess.run([manager, 'default', 'beta'], stderr=quiet, check=True)
    assert os.getxattr(settings, 'user.elan-test') == b'old metadata'
PYTEST
fi
printf 'elan default tests passed (%s cases, concurrent writers, and linked settings)\n' "$(cat "$work/count")"
