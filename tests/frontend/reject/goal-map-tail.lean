theorem badMapTail (p q : Prop) (hp : p) (hq : q) : (p ∧ q) ∧ p := by
  constructor
  constructor <;> assumption
