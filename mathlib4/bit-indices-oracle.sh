#!/bin/sh
# Compare against the published Nat.bitIndices in either compiled form.
set -eu

case "$#:${1-}" in
    2:*) mode=olean ;;
    5:--published) mode=published; shift ;;
    *)
        printf '%s\n' \
            'usage: bit-indices-oracle.sh LEAN ASSEMBLY_READER' \
            '       bit-indices-oracle.sh --published LEAN ASSEMBLY_READER LTAR_READER ARCHIVE' >&2
        exit 2 ;;
esac
lean=$1
reader=$2
test "$("$lean" --githash)" = 6caaee842e9495688c1567e78c0e68dbb96942aa || {
    printf '%s\n' 'Lean v4.19.0 Linux x86-64 required' >&2
    exit 2
}
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT HUP INT TERM

cat > "$work/Queries.lean" <<'LEAN'
import Init

def main : IO Unit := do
  for n in [:512] do
    IO.println n
  for k in [25,26,27,28,31,32,33,53,63,64,65,127,128,129,255,256,511,512,1023,1024,2048] do
    let p : Nat := 2^k
    for n in [p-1, p, p+1, p+2^(k/2)+1, p/3] do
      IO.println n
  let mut mixed : Nat := 123456789
  for _ in [:32] do
    mixed := (mixed * 6364136223846793005 + 1442695040888963407) % (2^333)
    IO.println mixed
  for n in [0, 1, 2^127-1, 2^2048+1] do
    IO.println ("00000000000000000" ++ toString n)
LEAN
run_lean() {
    out=$1; shift
    if ! "$lean" --run "$@" > "$out"; then
        cat "$out" >&2
        exit 1
    fi
}
run_lean "$work/queries" "$work/Queries.lean"
test "$(wc -l < "$work/queries")" -eq 653

if test "$mode" = olean; then
    module=
    saved_ifs=$IFS
    IFS=:
    set -f
    for base in ${LEAN_PATH-}; do
        candidate="${base:-.}/Mathlib/Data/Nat/BitIndices.olean"
        if test -f "$candidate"; then module=$candidate; break; fi
    done
    set +f
    IFS=$saved_ifs
    test -n "$module" || {
        printf '%s\n' 'set LEAN_PATH to the Mathlib v4.19.0 and dependency cache directories' >&2
        exit 2
    }
    printf '%s  %s\n' c5f17a6ae0246dc0c34ce1080dd3750137300a453cb4b5275f2314222a2eb67c "$module" | sha256sum -c - >/dev/null
    cat > "$work/BitIndicesOracle.lean" <<'LEAN'
import Mathlib.Data.Nat.BitIndices

def main (args : List String) : IO Unit := do
  let [path] := args | throw <| IO.userError "expected query file"
  for digits in (← IO.FS.lines path) do
    let some n := digits.toNat? | throw <| IO.userError s!"invalid test integer {digits}"
    IO.println (Nat.bitIndices n)
LEAN
    run_lean "$work/mathlib" "$work/BitIndicesOracle.lean" "$work/queries"
else
    archive=$4
    printf '%s  %s\n' 68c3083654222cc9546dc02aa46f0b39e0b6a88c2bbb5b5f198ba376228469f9 "$archive" | sha256sum -c - >/dev/null
    "$3" --cat "$archive" '././././.lake/build/ir/Mathlib/Data/Nat/BitIndices.c' > "$work/BitIndices.c"
    printf '%s  %s\n' bdf4ba0ba8014f51b6a51b2026e5a4298517c182c1a59872ba975e7a2bc8618e "$work/BitIndices.c" | sha256sum -c - >/dev/null
    cat > "$work/driver.c" <<'DRIVER'
#define _GNU_SOURCE
#include <lean/lean.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern void lean_initialize_runtime_module(void);
extern lean_object *l_Nat_bitIndices(lean_object *);

int main(void) {
    char *line = NULL;
    size_t capacity = 0;
    lean_initialize_runtime_module();
    lean_io_mark_end_initialization();
    while (getline(&line, &capacity, stdin) >= 0) {
        line[strcspn(line, "\r\n")] = '\0';
        lean_object *n = lean_cstr_to_nat(line);
        lean_object *list = l_Nat_bitIndices(n);
        putchar('[');
        for (lean_object *p = list; !lean_is_scalar(p); p = lean_ctor_get(p, 1)) {
            /* Indices in the test corpus fit a tagged natural. */
            printf("%s%zu", p == list ? "" : ", ", lean_unbox(lean_ctor_get(p, 0)));
        }
        puts("]");
        lean_dec(list);
        lean_dec(n);
    }
    free(line);
    return ferror(stdin) || fclose(stdout) != 0;
}
DRIVER
    prefix=$("$lean" --print-prefix)
    ${CC:-cc} -O2 -ffunction-sections -fdata-sections -I"$prefix/include" \
        "$work/driver.c" "$work/BitIndices.c" -L"$prefix/lib/lean" \
        -Wl,-rpath,"$prefix/lib/lean" -Wl,--gc-sections -lleanshared -o "$work/published"
    "$work/published" < "$work/queries" > "$work/mathlib"
fi
while IFS= read -r n; do "$reader" bitindices "$n"; done < "$work/queries" > "$work/assembly"
test "$(wc -l < "$work/mathlib")" -eq 653
cmp "$work/mathlib" "$work/assembly"
printf '653 pinned Mathlib v4.19.0 Nat.bitIndices comparisons passed (%s)\n' "$mode"
