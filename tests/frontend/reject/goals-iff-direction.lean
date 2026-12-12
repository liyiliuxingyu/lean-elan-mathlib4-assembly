theorem invalidGoals10 (p q : Prop) (f : p → q) : p ↔ q := by constructor; exact f; exact f
