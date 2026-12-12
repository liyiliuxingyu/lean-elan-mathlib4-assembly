theorem invalidGoals11 (p : Prop) (hp : p) : p ∧ p := by left; exact hp; exact hp
