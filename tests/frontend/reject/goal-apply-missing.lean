theorem badRuleMissing (p q r : Prop) (hp : p) (f : p → q → r) : r := by
  apply f
  exact hp
