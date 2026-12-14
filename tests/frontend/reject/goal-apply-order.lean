theorem badRuleOrder (p q r : Prop) (hp : p) (hq : q) (f : p → q → r) : r := by
  apply f
  exact hq
  exact hp
