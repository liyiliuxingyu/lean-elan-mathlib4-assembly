theorem invalidGoals2 (p q : Prop) (hp : p) (hq : q) : p ∧ q := by constructor; exact hp; exact hq; exact hp
