def inWindow (x lo hi : UInt64) : UInt64 :=
  if (lo ≤ x ∧ x < hi) ∨ (hi < lo ∧ (x ≥ lo ∨ ¬ hi ≤ x)) then 1 else 0
