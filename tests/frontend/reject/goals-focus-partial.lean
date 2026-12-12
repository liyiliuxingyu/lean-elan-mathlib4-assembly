theorem invalidGoals7 (p q : Prop) (hp : p) (hq : q) : (p ∧ q) ∧ q := by
  constructor
  · constructor
    exact hp
  · exact hq
  · exact hq
