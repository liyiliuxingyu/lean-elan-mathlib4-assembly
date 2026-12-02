theorem s14Pair (p q : Prop) (hp : p) (hq : q) : And p q := And.intro hp hq
theorem s14Unpair (p q : Prop) (z : p ∧ q) : q ∧ p := And.intro (And.right z) (And.left z)
theorem s14Combine : (True ∧ True) ∧ True := And.intro (And.intro True.intro True.intro) True.intro
theorem s14Composed (p q : Prop) (h : False) : p ∧ q := And.intro (False.elim h) (False.elim h)
theorem s14Curried (p q : Prop) : p → q → p ∧ q := And.intro
theorem s14Partial (p q : Prop) (h : p) : q → p ∧ q := And.intro h
theorem s14First (p q : Prop) : p ∧ q → p := And.left
theorem s14Last (p q : Prop) : p ∧ q → q := And.right

theorem s14RightAssoc (p q r : Prop) : p ∧ q ∧ r → q :=
  fun h => And.left (And.right h)

theorem s14LambdaPair (p q : Prop) (hq : q) : (p → p) ∧ q :=
  And.intro (fun h => h) hq

theorem s14'Root (True False And : Prop) (h : _root_.False) :
    _root_.And _root_.True And :=
  _root_.And.intro _root_.True.intro (_root_.False.elim h)

theorem s14Specialize (p q : Prop) (h : p ∧ q) : q ∧ p :=
  s14Unpair p q h

theorem s14LocalProjections (p q r : Prop) (h : p ∧ (q ∧ r)) : p ∧ r :=
  And.intro h.left h.right.right

theorem s14LocalContradiction (p : Prop) (h : False ∧ p) : p := h.left.elim

theorem s14ShadowedProjection (p q : Prop) (And : p ∧ q) : p := And.left

theorem s14ShadowedElimination (False : _root_.False) : True := False.elim

theorem s14ProjectFunction (p q : Prop) (f : p → q) (x : p) : q :=
  (And.left (And.intro f x)) x

theorem s14InstantiateCompound (p q : Prop) (h : p ∧ q) : True ∧ (p ∧ q) :=
  s14Unpair (p ∧ q) True (And.intro h True.intro)
