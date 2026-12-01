#!/bin/sh
# Evaluate the actual published Mathlib fastFib definitions under stock Lean.
# Usage: LEAN_PATH=<pinned cache paths> sh fib-oracle.sh LEAN ASSEMBLY_READER
set -eu
if test "$#" -ne 2; then
    printf '%s\n' 'usage: fib-oracle.sh LEAN ASSEMBLY_READER' >&2
    exit 2
fi
lean=$1
reader=$2
test "$("$lean" --githash)" = 6caaee842e9495688c1567e78c0e68dbb96942aa || {
    printf '%s\n' 'Lean v4.19.0 Linux x86-64 required' >&2
    exit 2
}
# Check the first matching module exactly as Lean resolves LEAN_PATH.
module=
saved_ifs=$IFS
IFS=:
set -f
for base in ${LEAN_PATH-}; do
    test -n "$base" || base=.
    candidate="$base/Mathlib/Data/Nat/Fib/Basic.olean"
    if test -f "$candidate"; then module=$candidate; break; fi
done
set +f
IFS=$saved_ifs
test -n "$module" || {
    printf '%s\n' 'set LEAN_PATH to the Mathlib v4.19.0 and dependency cache directories' >&2
    exit 2
}
printf '%s  %s\n'     f0a6e063f828e3ee79232d1222b5da650f252cf01c5f94a6891c0c4afeb2d083     "$module" | sha256sum -c - >/dev/null

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT HUP INT TERM
awk 'BEGIN {
    for(n=0;n<=256;n++) {print "fib",n; print "fibpair",n}
    count=split("511 512 513 999 1000 1001 2047 2048 2049 4095 4096 4097 9999 10000 20000",a," ")
    for(i=1;i<=count;i++) {print "fib",a[i]; print "fibpair",a[i]}
    for(i=0;i<64;i++) {
        n=(i*i*1543+71*i+19)%20001
        print "fib",n; print "fibpair",n
    }
    print "fib 0000000000"
    print "fibpair 0000000000"
    print "fib 00000100"
    print "fibpair 00000100"
}' > "$work/queries"
cat > "$work/FibOracle.lean" <<'LEAN'
import Mathlib.Data.Nat.Fib.Basic

def main (args : List String) : IO Unit := do
  let [path] := args | throw <| IO.userError "expected query file"
  for line in (← IO.FS.lines path) do
    let [op, index] := line.splitOn " " | throw <| IO.userError "invalid query"
    let some n := index.toNat? | throw <| IO.userError "invalid decimal"
    if op == "fib" then
      IO.println (Nat.fastFib n)
    else if op == "fibpair" then
      let pair := Nat.fastFibAux n
      IO.println s!"{pair.1} {pair.2}"
    else
      throw <| IO.userError "invalid operation"
LEAN
"$lean" --run "$work/FibOracle.lean" "$work/queries" > "$work/mathlib"
while read -r op n; do "$reader" "$op" "$n"; done < "$work/queries" > "$work/assembly"
cmp "$work/mathlib" "$work/assembly"
test "$(wc -l < "$work/queries")" -eq 676
printf '%s\n' '676 pinned Mathlib v4.19.0 fastFib / fastFibAux comparisons passed'
