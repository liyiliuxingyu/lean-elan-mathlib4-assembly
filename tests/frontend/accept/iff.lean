theorem equivBuild (p q : Prop) (f : p → q) (g : q → p) : p ↔ q :=
  Iff.intro f g

theorem equivProject (p q : Prop) (h : Iff p q) : (p → q) ∧ (q → p) :=
  And.intro (Iff.mp h) (_root_.Iff.mpr h)

theorem equivApply (p q : Prop) (h : p ↔ q) (x : q) : q := h.mp (h.mpr x)

theorem equivIdentity (p : Prop) : p <-> p := Iff.intro (fun x => x) (fun x => x)
theorem equivRefl (p : Prop) : p ↔ p := _root_.Iff.refl p
theorem equivImplicitRefl (p q : Prop) : (p ∨ q) ↔ (p ∨ q) := Iff.rfl

theorem equivSymm (p q : Prop) (h : p ↔ q) : q ↔ p := Iff.symm h
theorem equivTrans (p q r : Prop) (h : p ↔ q) (k : q ↔ r) : p ↔ r := Iff.trans h k
theorem equivFields (p q r : Prop) (h : (p ↔ q) ∧ (q ↔ r)) : r ↔ p :=
  h.right.symm.trans h.left.symm

theorem equivArrowLeft (p q r : Prop) (h : (p → q) ↔ r) : p → q ↔ r := h
theorem equivArrowRight (p q r : Prop) (h : p ↔ (q → r)) : p <-> q -> r := h
theorem equivOr (p q : Prop) (h : p ∨ q <-> q ∨ p) : Iff (p ∨ q) (q ∨ p) := h
theorem equivNested (p q : Prop) (h : (p ↔ q) ↔ (q ↔ p)) : (q ↔ p) ↔ (p ↔ q) := h.symm

theorem equivScope (p q : Prop) (Iff : _root_.Iff p q) (x : p) : q :=
  _root_.Iff.mp Iff x
theorem equivLocalField (p q : Prop) (Iff : p ↔ q) : q → p := Iff.mpr
theorem equivSpecialize (p q : Prop) : (p ↔ q) ↔ (p ↔ q) := equivRefl (p ↔ q)
