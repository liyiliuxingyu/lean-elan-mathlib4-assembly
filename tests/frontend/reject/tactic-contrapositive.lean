theorem stageTwentyInvalid14 (p q : Prop) (h : p → q) : ¬p → ¬q := by intro hp hq; exact hp (h hq)
