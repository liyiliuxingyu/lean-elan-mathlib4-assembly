theorem invalidGoals5 (p : Prop) : (p → p) ∧ p := by constructor; intro h; assumption; exact h
