theorem chainTactic (p : Prop) : p ↔ p := by
  constructor <;> intro h <;> exact h

theorem chainNested (p q : Prop) (hp : p) (hq : q) : (p ∧ q) ∧ (q ∧ p) := by
  constructor <;> constructor <;> assumption

theorem chainAndTail (p q : Prop) (hp : p) (hq : q) : (p ∧ q) ∧ p := by
  constructor
  constructor <;> assumption
  exact hp

theorem chainClosed (p : Prop) (hp : p) : p := by
  exact hp <;> constructor
  all_goals assumption
  done

theorem chainIntroMany (p q : Prop) : (p → q → q) ∧ (q → p → p) := by
  constructor <;> intro x y <;> exact y

theorem groupedAll (p q : Prop) : (p → p) ∧ (q → q) := by
  constructor
  all_goals intro x
  all_goals have saved := x
  rotate_left
  exact saved
  exact saved
  done

theorem scopedGoals (p q : Prop) (hp : p) : (q → q) ∧ p := by
  constructor
  focus intro hp
  rotate_right
  exact hp
  exact hp

theorem reorderedGoals (p q r : Prop) (hp : p) (hq : q) (hr : r) : (p ∧ q) ∧ r := by
  constructor
  constructor
  rotate_left 18446744073709551616
  exact hq
  rotate_right 5
  exact hp
  exact hr

theorem splitAll (p q : Prop) (hp : p) (hq : q) : (p ∧ q) ∧ (q ∧ p) := by
  constructor
  all_goals constructor
  (exact hp; exact hq)
  focus { exact hq }
  exact hp
  skip
  done

theorem innerProof (p q : Prop) : (p → p ∧ p) ∧ (q → q ∧ q) := by
  constructor <;> (intro h; constructor <;> (have k := h; exact k))

theorem separateScopes (p q : Prop) : (p → p) ∧ (q → q) := by
  constructor
  all_goals
    intro h
    have copy := h
    exact copy

theorem tacticWords (p : Prop) (all_goals focus skip done rotate_left rotate_right : p) : p := by
  exact all_goals
