#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Compare the independent statement decision with genuine compiled Lean types.
set -eu
reader=$1
lean=${LEAN:-lean}
test "$("$lean" --githash)" = 6caaee842e9495688c1567e78c0e68dbb96942aa
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
trap 'exit 1' HUP INT TERM
cd "$scratch"
cat > PropOracle.lean <<'LEAN'
import Init
namespace PropOracle
 theorem identity (p : Prop) : p → p := fun h => h
 theorem swap (p q : Prop) : p ∧ q → q ∧ p := fun h => ⟨h.2, h.1⟩
 theorem excludedMiddle (p : Prop) : p ∨ ¬p := Classical.em p
 theorem doubleNegation (p : Prop) : ¬¬p → p := fun h => Classical.byContradiction h
 theorem peirce (p q : Prop) : ((p → q) → p) → p := by
  intro h
  exact Classical.byContradiction (fun hp => hp (h (fun a => False.elim (hp a))))
 theorem nested : (∀ p : Prop, p) → False := fun h => h False
 theorem nestedIff : (∀ p : Prop, p) ↔ False := ⟨fun h => h False, False.elim⟩
 theorem deMorgan (p q : Prop) : ¬(p ∧ q) ↔ ¬p ∨ ¬q := by
  classical
  constructor
  · intro h
    by_cases hp : p
    · exact Or.inr (fun hq => h ⟨hp, hq⟩)
    · exact Or.inl hp
  · intro h both
    cases h with
    | inl hp => exact hp both.1
    | inr hq => exact hq both.2
 theorem hiddenUnknown : True ∨ (0 = 0) := Or.inl True.intro
 theorem hiddenUnknownArrow : False → (0 = 0) := False.elim
 theorem equality (p : Prop) : p = p := rfl
end PropOracle
LEAN
"$lean" -o PropOracle.olean PropOracle.lean
status=0
"$reader" --decide-prop PropOracle.olean \
    PropOracle.identity PropOracle.swap PropOracle.excludedMiddle \
    PropOracle.doubleNegation PropOracle.peirce PropOracle.nested \
    PropOracle.nestedIff PropOracle.deMorgan PropOracle.hiddenUnknown \
    PropOracle.hiddenUnknownArrow PropOracle.equality > out 2> err || status=$?
test "$status" -eq 1
test ! -s err
for name in identity swap excludedMiddle doubleNegation peirce nested nestedIff deMorgan; do
    printf 'classical-tautology\tPropOracle.%s\n' "$name"
done > want
for name in hiddenUnknown hiddenUnknownArrow equality; do
    printf 'not-established\tPropOracle.%s\n' "$name"
done >> want
cmp want out
printf '%s\n' 'eight genuine Lean propositions decided; three unsupported full types rejected'
