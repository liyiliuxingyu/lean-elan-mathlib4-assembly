theorem badMapLocal (p q : Prop) : (p → p) ∧ (q → q) := by
  constructor
  all_goals intro h
  focus have copy := h
  exact copy
  exact copy
