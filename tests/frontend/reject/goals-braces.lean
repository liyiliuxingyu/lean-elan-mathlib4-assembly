theorem invalidGoals9 (p q : Prop) (hp : p) (hq : q) : p ∧ q := by constructor; {exact hp; exact hq}
