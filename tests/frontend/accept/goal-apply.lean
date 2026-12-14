theorem swappedPairRule (p q : Prop) (hp : p) (hq : q) : q ∧ p := And.intro hq hp

theorem directApply (p q : Prop) (hp : p) (f : p → q) : q := by
  apply f
  exact hp

theorem localRule (p q r : Prop) (hp : p) (hq : q) (f : p → q → r) : r := by
  apply f
  exact hp
  exact hq

theorem partialRule (p q r : Prop) (hp : p) (f : p → q → r) : q → r := by
  apply f
  exact hp

theorem swappedPairUse (p q : Prop) (hp : p) (hq : q) : p ∧ q := by
  apply swappedPairRule
  exact hq
  exact hp

theorem swappedPairExplicit (p q : Prop) (hp : p) (hq : q) : p ∧ q := by
  apply swappedPairRule q p hq
  assumption

theorem applyNested (p q : Prop) (f : p → q) (hp : p) : q ∧ q := by
  apply And.intro <;> apply f <;> assumption

theorem applyComposition (p q r : Prop) (f : p → q) (g : q → r) : p → r := by
  intro x
  apply g
  apply f x

theorem applyMixed (p q : Prop) (hp : p) : (p ∨ q) ∧ (q ∨ p) := by
  apply And.intro
  · apply Or.inl
    exact hp
  · apply Or.inr
    exact hp

theorem applyDirection (p q : Prop) (e : p ↔ q) (hp : p) : q := by
  apply e.mp
  exact hp

theorem applyWithLocal (p q : Prop) (hp : p) (f : p → q) : p ∧ q := by
  apply And.intro hp
  apply f
  exact hp
