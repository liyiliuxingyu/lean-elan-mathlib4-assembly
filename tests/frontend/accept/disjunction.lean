theorem sumSwap (p q : Prop) (h : p ∨ q) : q ∨ p :=
  Or.elim h (fun hp => Or.inr hp) (fun hq => Or.inl hq)

theorem sumLeft (p q : Prop) : p → Or p q := Or.inl
theorem sumRight (p q : Prop) : q → Or p q := _root_.Or.inr

theorem sumAssoc (p q r : Prop) (h : (p ∨ q) ∨ r) : p ∨ q ∨ r :=
  h.elim (fun k => k.elim Or.inl (fun hq => Or.inr (Or.inl hq)))
         (fun hr => Or.inr (Or.inr hr))

theorem sumPrec (p q r : Prop) : p ∧ q ∨ r → (p ∨ r) ∧ (q ∨ r) :=
  fun h => h.elim (fun hpq => And.intro (Or.inl hpq.left) (Or.inl hpq.right))
                  (fun hr => And.intro (Or.inr hr) (Or.inr hr))

theorem sumShadow (p q : Prop) (Or : _root_.Or p q) : q ∨ p :=
  Or.elim _root_.Or.inr _root_.Or.inl

theorem sumMixed (p q : Prop) (h : True ∧ (p ∨ q)) (f : p → True) (g : q → True) : True :=
  h.right.elim f g

theorem sumPartial (p q r : Prop) (h : p ∨ q) : (p → r) → (q → r) → r := h.elim

theorem sumSpecialize (p q r : Prop) (h : p ∧ q ∨ r) : r ∨ p ∧ q :=
  sumSwap (And p q) r h
