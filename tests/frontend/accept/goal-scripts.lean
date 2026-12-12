theorem splitReorder (p q : Prop) (hp : p) (hq : q) : q ∧ p := by
  constructor
  · exact hq
  · exact hp

theorem splitEquivalence (p q : Prop) : p ∧ q ↔ q ∧ p := by
  constructor
  · intro h
    constructor
    · exact h.right
    · exact h.left
  · intro h
    constructor
    · exact h.right
    · exact h.left

theorem splitDisjunction (p q : Prop) (hp : p) : (p ∨ q) ∧ (q ∨ p) := by
  constructor
  . left
    assumption
  . right
    exact hp

theorem splitSequential (p q : Prop) (hp : p) (hq : q) : (True ∧ p) ∧ q := by
  constructor; constructor; constructor; exact hp; exact hq

theorem splitBraced (p : Prop) : (p → p) ∧ (¬p → ¬p) := by
  constructor; { intro x; exact x }; { intro x; assumption }

theorem splitScopes (p q : Prop) (hp : p) (hq : q) : q ∧ p := by
  constructor
  · have hp : q := hq
    exact hp
  · exact hp

theorem splitLocal (p q : Prop) (hp : p) (hq : q) : p ∧ q := by
  have swapped : q ∧ p := by
    constructor
    · exact hq
    · exact hp
  constructor
  · exact swapped.right
  · exact swapped.left

theorem splitChoice (p q : Prop) (hp : p) : p ∨ q := by constructor; exact hp

theorem splitMixed (p : Prop) : True ∧ (p → p) := by
  constructor
  ·
    constructor
  intro
  assumption

theorem splitNames (p : Prop) (constructor left right : p) : p ∧ p := by
  constructor; exact constructor; exact left

theorem splitPrevious (p q : Prop) (h : p ∧ q) : q ∧ p :=
  Iff.mp (splitEquivalence p q) h

theorem splitIndented (p q : Prop) (hp : p) (hq : q) : p ∧ q := by
  constructor; ·
    exact hp
  · exact hq

theorem splitTerminated (p q : Prop) (hp : p) (hq : q) : p ∧ q := by
  constructor; · exact hp;; · exact hq
