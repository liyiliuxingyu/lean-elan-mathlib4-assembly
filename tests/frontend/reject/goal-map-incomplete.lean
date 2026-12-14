theorem badMapIncomplete (p : Prop) : p ↔ p := by
  constructor <;> intro h
  exact h
  done
