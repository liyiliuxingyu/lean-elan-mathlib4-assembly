theorem tacticId (p : Prop) : p → p := by intro x; exact x
theorem tacticHidden (p : Prop) : p → p := by intro; assumption
theorem tacticWild (p : Prop) : p → p := by intro _; assumption

theorem tacticComp (p q r : Prop) : (p → q) → (q → r) → p → r := by
  intro f g x
  have y : q := f x
  exact g y

theorem tacticNested (p q : Prop) (e : p ↔ q) : ¬q → ¬p := by
  intro hn hp
  have hq : q := by
    exact e.mp hp
  exact hn hq

theorem tacticMultiple (p q : Prop) : p ∧ q → p := by
  intro z
  have : p := z.left
  assumption

theorem tacticHiddenEarlier (p q : Prop) (h : q) : p → q := by
  intro h
  assumption

theorem tacticLambda (p : Prop) (h : p) : p :=
  (by intro k; assumption : p → p) h

theorem tacticSubgoal (p q : Prop) (hp : p) (hq : q) : q ∧ p :=
  And.intro (by assumption) (by exact hp)

theorem tacticLocal (p q : Prop) (h : p ∧ q) : q ∧ p := by
  let pq : Prop := q ∧ p
  let proof : pq := And.intro
    h.right
    h.left
  exact proof

theorem tacticName (p : Prop) (intro exact assumption : p) : p :=
  by exact exact

theorem tacticFromLocal (p : Prop) (hp : p) : p :=
  let f : p → p := (by intro h; exact h); f hp

theorem tacticAlias (p : Prop) (np : p → False) : ¬p := by assumption
