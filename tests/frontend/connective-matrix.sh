#!/bin/sh
# Cross every candidate proof with every goal in the same local context.
# One Lean process checks all independent declarations. Compare diagnostics
# by source line with the native exit status for the individual declaration.
set -eu
if [ "$#" -ne 2 ]; then
    echo "usage: $0 NATIVE_CHECKER LEAN_4_19" >&2
    exit 2
fi
native=$1
lean=$2
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM

cat >"$tmp/goals" <<'EOF'
p
q
True
False
p ∧ q
q ∧ p
p → q
p ∧ q → p
q → p ∧ q
False → p
(p → p) ∧ q
p ∨ q
q ∨ p
p ∨ q → p
(p → True) → (q → True) → True
p ∨ q ∧ p
p ∧ q ∨ p
p ∨ q ∨ p
p ↔ q
q <-> p
p ↔ p
q → p
(p ↔ q) → q → p
(p ↔ q) → (q ↔ p)
p → q ↔ q → p
(p ∨ q) ↔ (p ∨ q)
EOF
cat >"$tmp/terms" <<'EOF'
True.intro
False.elim
False.elim hf
False.elim hp
And.intro hp hq
And.intro hq hp
And.intro hp
And.intro
And.left
And.right
And.left pair
pair.right
nest.right.left
And.left (And.intro hp hq)
And.left (False.elim hf)
And.left (And.intro True.intro hp)
And.intro (fun x => x) hq
And.intro (False.elim hf) hq
(And.left (And.intro f hp)) hp
And.right (And.intro True.intro f) hp
False.elim hf hp
hf.elim
pair.left
And.left hp
And.intro True.intro True.intro
And.intro (fun (x : p) => x) hq
And.left (And.intro hp (fun (x : p) => p))
And.left (And.intro hp And.left)
And.intro (And.left pair) (And.right pair)
And.right (And.intro And.intro hf)
And.left (And.intro And.left hf) pair
And.left (And.intro hf hf).left
Or.inl hp
Or.inr hq
Or.inl pair
Or.inr (Or.inl hp)
Or.inr (Or.inl hq)
Or.inr (And.intro hq hp)
Or.inl (Or.inr hp)
Or.inr
Or.inl
Or.elim
Or.elim disj
disj.elim
disj.elim (fun x => x) (fun y => y)
disj.elim Or.inr Or.inl
Or.elim disj (fun _ => hp) (fun _ => hp)
Or.elim (Or.inl hp) (fun x => x) (fun _ => hp)
Or.elim (Or.inr hp) (fun (x : q) => hp) (fun y => y)
Or.elim hf (fun x => x) (fun _ => hq)
disj.left
Or.inl (False.elim hf)
Or.inr (False.elim hf)
Iff.intro f e.mpr
Iff.intro e.mpr f
Iff.intro (fun x => x) (fun x => x)
Iff.intro
Iff.mp
Iff.mpr
Iff.mp e
Iff.mpr e
Iff.mp e hp
e.mpr hq
e.symm.mp hq
e.symm.mpr hp
Iff.refl
Iff.refl (p ∨ q)
Iff.rfl
Iff.symm
Iff.symm e
Iff.trans
e.trans e.symm
e.symm.trans
Iff.trans Iff.rfl e
Iff.trans e Iff.rfl
Iff.mpr (Iff.intro f e.mpr) hq
Iff.mp (False.elim hf) hp
Iff.mp pair
pair.left.mp
Iff.intro e.mpr e.mpr
e.mp hq
Iff.refl hp
EOF

awk '
    NR == FNR { goals[++n] = $0; next }
    {
        for (g = 1; g <= n; g++) {
            print "theorem matrix" row++ " (p q : Prop) (hp : p) (hq : q) (hf : False)" \
                " (e : p ↔ q) (disj : p ∨ q) (f : p → q) (pair : p ∧ q) (nest : p ∧ q ∧ p) : " goals[g] " := " $0
        }
    }
' "$tmp/goals" "$tmp/terms" >"$tmp/matrix.lean"

# Cross both bracketings with every pair of surface operators. The binder
# has a known grouping; its type must agree with the unparenthesized goal.
awk 'BEGIN {
    n = split("∧ ∨ → -> ↔ <->", op, " ")
    for (i = 1; i <= n; i++) for (j = 1; j <= n; j++) {
        goal = "p " op[i] " q " op[j] " r"
        left = "(p " op[i] " q) " op[j] " r"
        right = "p " op[i] " (q " op[j] " r)"
        prefix = "theorem grouping" i "_" j
        print prefix "L (p q r : Prop) (h : " left ") : " goal " := h"
        print prefix "R (p q r : Prop) (h : " right ") : " goal " := h"
    }
}' >>"$tmp/matrix.lean"

oracle_status=0
"$lean" -j1 "$tmp/matrix.lean" >"$tmp/diagnostics" 2>&1 || oracle_status=$?
if [ "$oracle_status" -ne 1 ]; then
    cat "$tmp/diagnostics" >&2
    exit 1
fi
awk -F: -v path="$tmp/matrix.lean" '$1 == path && $4 == " error" {print $2}' \
    "$tmp/diagnostics" | sort -nu >"$tmp/rejected"
# Pin the distribution as well as comparing every case. This catches a
# broken oracle invocation or a change to the expected diagnostic format.
if [ "$(wc -l <"$tmp/matrix.lean")" -ne 2204 ] || [ "$(wc -l <"$tmp/rejected")" -ne 2032 ]; then
    echo 'Unexpected Lean 4.19.0 oracle result for the connective matrix' >&2
    exit 1
fi
awk 'NR == FNR { rejected[$1] = 1; next } { print (FNR in rejected), $0 }' \
    "$tmp/rejected" "$tmp/matrix.lean" >"$tmp/classified"
while read -r expected declaration; do
    printf '%s\n' "$declaration" >"$tmp/one.lean"
    actual=0
    "$native" "$tmp/one.lean" >"$tmp/stdout" 2>"$tmp/stderr" || actual=$?
    if [ "$actual" -ne "$expected" ] || [ -s "$tmp/stdout" ]; then
        echo "Lean result $expected, native result $actual" >&2
        echo "$declaration" >&2
        cat "$tmp/stdout" "$tmp/stderr" >&2
        exit 1
    fi
done <"$tmp/classified"
echo 'Matched Lean 4.19.0 on 2,204 connective cases (172 accepted, 2,032 rejected).'
