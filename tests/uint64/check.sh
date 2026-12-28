#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
export LC_ALL=C
bin=$1
lean=${2-}
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
trap 'exit 1' HUP INT TERM

if [ -n "$lean" ]; then
    test "$("$lean" --githash)" = 6caaee842e9495688c1567e78c0e68dbb96942aa
fi
cat > "$w/vectors" <<'VECTORS'
2 3 5 7 11 13
0 0 0 0 0 0
18446744073709551615 1 18446744073709551614 3 18446744073709551613 5
9223372036854775808 18446744073709551615 0 18446744073709551615 2 9223372036854775807
VECTORS
awk 'BEGIN { x=2359; for (i=0;i<60;i++) { for (j=0;j<6;j++) {
  x=(x*25173+13849)%65536; printf "%s%d",j?" ":"",x }; print "" }}' >> "$w/vectors"
sed 's/ /,/g; s/^/.quad /' "$w/vectors" > "$w/vectors.inc"
as --64 -I "$w" -o "$w/harness.o" "$here/run-generated.s"

oracle() {
    {
        echo 'set_option linter.unusedVariables false'
        cat "$1"
        echo 'def main : IO Unit := do'
        awk -v name="$2" -v n="$3" '{ printf "  IO.println (%s",name;
            for (i=1;i<=n;i++) printf " %s",$i; print ")" }' "$w/vectors"
    } > "$w/Oracle.lean"
    "$lean" --run "$w/Oracle.lean" > "$w/expected"
}

count=0
while IFS='|' read -r name arity source fixed reference_sha256; do
    count=$((count + 1))
    case "$source" in
        @*) cp "$here/modules/${source#@}" "$w/source.lean" ;;
        *) printf '%s\n' "$source" > "$w/source.lean" ;;
    esac
    "$bin" "$w/source.lean" > "$w/generated.s"
    "$bin" - < "$w/source.lean" > "$w/from-stdin.s"
    cmp "$w/generated.s" "$w/from-stdin.s"
    as --64 -o "$w/generated.o" "$w/generated.s"
    test -z "$(nm -u "$w/generated.o")"
    ld -m elf_x86_64 -o "$w/run" "$w/harness.o" "$w/generated.o"
    "$w/run" > "$w/result.bin"
    od -An -tu8 -w8 -v "$w/result.bin" | awk '{print $1}' > "$w/actual"
    test "$(wc -l < "$w/actual")" -eq 64
    test "$(head -n 1 "$w/actual")" = "$fixed" || { echo "$name failed fixed check" >&2; exit 1; }
    # Verify all 64 numeric outputs against the archived official Lean results.
    hash=$(sha256sum "$w/actual")
    test "${hash%% *}" = "$reference_sha256" || { echo "$name failed upstream digest" >&2; exit 1; }
    if [ -n "${NATIVE_LEAN-}" ]; then
        # Two independent encoders and the same assembly caller. Compare
        # the raw 64-word result vectors, including all high bits.
        obj="$w/direct-$count.o"
        PATH=/nonexistent "$NATIVE_LEAN" --compile-u64-o "$w/source.lean" "$obj"
        "$NATIVE_LEAN" --compile-u64-o - - < "$w/source.lean" > "$w/pipe.o"
        cmp "$obj" "$w/pipe.o"
        test -z "$(nm -u "$obj")"
        readelf -SW "$obj" | grep -q '\.note.GNU-stack'
        readelf -sW "$obj" | grep -Eq 'FUNC +GLOBAL +DEFAULT +1 lean_u64_eval$'
        ld -m elf_x86_64 -o "$w/run-native" "$w/harness.o" "$obj"
        "$w/run-native" > "$w/direct.bin"
        cmp "$w/direct.bin" "$w/result.bin"
        PATH=/nonexistent "$NATIVE_LEAN" --disassemble-u64-o "$obj" > "$w/recovered.s"
        "$NATIVE_LEAN" --disassemble-u64-o - < "$obj" > "$w/recovered-pipe.s"
        cmp "$w/generated.s" "$w/recovered.s"
        cmp "$w/recovered.s" "$w/recovered-pipe.s"
        PATH=/nonexistent "$NATIVE_LEAN" --assemble-u64 "$w/recovered.s" "$w/rebuilt-$count.o"
        cmp "$obj" "$w/rebuilt-$count.o"
        as --64 -o "$w/recovered.o" "$w/recovered.s"
        ld -m elf_x86_64 -o "$w/run-recovered" "$w/harness.o" "$w/recovered.o"
        "$w/run-recovered" > "$w/recovered.bin"
        cmp "$w/recovered.bin" "$w/result.bin"
    fi
    if [ -n "$lean" ]; then
        oracle "$w/source.lean" "$name" "$arity"
        diff -u "$w/expected" "$w/actual"
    fi
done < "$here/programs.txt"

if [ -n "${NATIVE_LEAN-}" ]; then
    echo 'existing file' > "$w/keep.o"
    rc=0
    "$NATIVE_LEAN" --compile-u64-o "$w/source.lean" "$w/keep.o" 2>/dev/null || rc=$?
    test "$rc" = 2 && test "$(cat "$w/keep.o")" = 'existing file' || exit 1
    rc=0
    "$NATIVE_LEAN" --compile-u64-o "$w/source.lean" - >/dev/full 2>"$w/err" || rc=$?
    test "$rc" = 2
    rc=0
    "$NATIVE_LEAN" --disassemble-u64-o "$obj" >/dev/full 2>"$w/err" || rc=$?
    test "$rc" = 2
    python3 "$here/recover.py" "$NATIVE_LEAN"
    python3 -B "$here/assemble.py" "$NATIVE_LEAN"
    echo "ELF64 direct object writer and recovered assembly: $count functions, 64 calls each matched GNU as"
fi

# Previously the lexer rejected 0x11. It must now produce the same code as 17.
for lit in 0x11 17; do
    printf 'def u64PortHex : UInt64 := %s\n' "$lit" > "$w/$lit.lean"
    "$bin" "$w/$lit.lean" > "$w/$lit.s"
    if [ -n "${NATIVE_LEAN-}" ]; then
        "$NATIVE_LEAN" --compile-u64-o "$w/$lit.lean" "$w/$lit.o"
    fi
done
cmp "$w/0x11.s" "$w/17.s"
if [ -n "${NATIVE_LEAN-}" ]; then cmp "$w/0x11.o" "$w/17.o"; fi

bad() {
    rc=0
    "$bin" "$w/Reject.lean" > "$w/stdout" 2> "$w/stderr" || rc=$?
    test "$rc" = 1 && test ! -s "$w/stdout" && test -s "$w/stderr" || {
        echo 'incorrect status or partial assembly on rejected input' >&2
        head -c 160 "$w/Reject.lean" >&2
        exit 1; }
    if [ -n "${NATIVE_LEAN-}" ]; then
        rc=0
        "$NATIVE_LEAN" --compile-u64-o "$w/Reject.lean" "$w/Rejected.o" > "$w/stdout" 2>"$w/binerr" || rc=$?
        test "$rc" = 1 && test ! -s "$w/stdout" && test ! -e "$w/Rejected.o" || exit 1
        cmp "$w/binerr" "$w/stderr"
    fi
}
while IFS= read -r line; do
    printf '%s\n' "$line" > "$w/Reject.lean"
    bad
done <<'BAD'
def u64PortBad (x : UInt64) : UInt64 := absent
def u64PortBad (x : Nat) : UInt64 := x
def u64PortBad (x : UInt64) : Nat := x
def u64PortBad : UInt64 := (2 + 4
def u64PortBad : UInt64 := 2(3)
def u64PortBad : UInt64 := 0x11g
def u64PortBad : UInt64 := 2 + 4 * /- incomplete
def u64PortBad (a b c d e f g : UInt64) : UInt64 := a
def u64PortBad : UInt64 := 1 def u64PortExtra : UInt64 := missingSecondBody
def id : UInt64 := 4
def portOld : UInt64 := portNew def portNew : UInt64 := 1
def portLoop (x : UInt64) : UInt64 := portLoop x
def portSame : UInt64 := 1 def portSame : UInt64 := 2
def portF (x : UInt64) : UInt64 := x def portG : UInt64 := portF
def portF (x : UInt64) : UInt64 := x def portG : UInt64 := portF 1 2
def portF (x : UInt64) : UInt64 := x def portG : UInt64 := portF(1)
def portF (x : UInt64) : UInt64 := x def portG : UInt64 := portF portF 1
def portF (x : UInt64) : UInt64 := x def portG (portF : UInt64) : UInt64 := portF 1
BAD
rejected_sources() {
    rejects=0
    while IFS= read -r line; do
        rejects=$((rejects + 1))
        printf '%s\n' "$line" > "$w/Reject.lean"
        bad
        if [ -n "$lean" ]; then
            if "$lean" "$w/Reject.lean" > "$w/diagnostics" 2>&1; then
                echo "Lean accepted $1 rejection $rejects" >&2
                exit 1
            fi
            grep -q 'error:' "$w/diagnostics"
        fi
    done < "$here/$1-reject.txt"
}
rejected_sources bitwise
bitwise_rejects=$rejects
rejected_sources control
control_rejects=$rejects
# Official Lean evaluates this accepted expression to zero for every test vector.
# The subset rejects it because its literal subtraction would wrap in UInt64.
cp "$here/unsupported/bit-oversized-sub.lean" "$w/Reject.lean"
bad
if [ -n "$lean" ]; then
    oracle "$w/Reject.lean" portBitOversizedSub 1
    awk '{print "0"}' "$w/vectors" > "$w/zeroes"
    cmp "$w/expected" "$w/zeroes"
fi
awk 'BEGIN { printf "def u64PortDeep : UInt64 := ";
 for(i=0;i<5000;i++) printf "("; printf "0"; for(i=0;i<5000;i++) printf ")"; print "" }' > "$w/Reject.lean"
bad
# A deeply nested let or if must hit the same recursion guard as parentheses.
for prefix in 'let n : UInt64 := 0; ' 'if (1 : UInt64) = 0 then 2 else '; do
    awk -v prefix="$prefix" 'BEGIN { printf "def u64PortDeep : UInt64 := ";
        for(i=0;i<5000;i++) printf "%s",prefix; print "0" }' > "$w/Reject.lean"
    bad
    grep -q 'resource limit' "$w/stderr"
done
rc=0
"$bin" "$w/source.lean" > /dev/full 2> "$w/stderr" || rc=$?
test "$rc" = 2
test -s "$w/stderr"
echo "UInt64 native compiler: $count programs, 64 native results each, rejection and output checks passed ($bitwise_rejects invalid bitwise sources, $control_rejects invalid let/if sources, 1 upstream-valid subset rejection)"
if [ -n "$lean" ]; then echo "$((count * 64)) results matched Lean v4.19.0"; fi
