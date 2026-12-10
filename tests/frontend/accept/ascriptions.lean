theorem ascrPair (p q : Prop) (h : p ∧ q) : (p : Prop) :=
  ((And.left : p ∧ q → p) (h : p ∧ q) : p)
theorem ascrLambda (p : Prop) : p → p :=
  (fun h => h : p → p)
theorem ascrCall (p : Prop) (hp : p) : p :=
  (fun f => f hp : (p → p) → p) (fun h => h)
theorem ascrNeg (p : Prop) : ((¬p : Prop) → Not p : Prop) :=
  fun n => (n : ((p : Prop)) → False)
theorem ascrApply (p : Prop) (np : ¬p) : ¬p :=
  (ascrLambda ((Not p : Prop) : Prop) : ¬p → ¬p) np
theorem ascrInline (p q : Prop) (hp : p) (hq : q) : p ∧ q :=
  And.intro (hp : p) (hq : q)
