theorem duplicateRule (p : Prop) (h : p) : p ∧ p := And.intro h h
theorem badRuleQuantifier (p q : Prop) (hp : p) : p ∧ q := by
  apply duplicateRule
  exact hp
