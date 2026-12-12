theorem invalidGoals4 (p q : Prop) (hp : p) : p ∧ p := by
  constructor
  · have h := hp
    exact h
  · exact h
