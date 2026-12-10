theorem negForms (p : Prop) (h : ¬p) : Not p := h
theorem negExpand (p : Prop) (h : p → False) : _root_.Not p := h
theorem negFold (p : Prop) (h : Not p) : p → False := h
theorem negSwap (p q : Prop) (hp : p) (h : ¬(p ∧ q)) : ¬q :=
  fun hq => h (And.intro hp hq)
theorem negSpecialize (p : Prop) (f : ¬¬p) : ¬p → False := negFold (¬p) f
theorem negMT (p q : Prop) : (p → q) → (q → False) → p → False := mt
theorem negMTRev (p q : Prop) : ¬q → (p → q) → ¬p := Not.imp
theorem negFalse : False → False := not_false
theorem negIntro (p : Prop) : (p → False) → ¬p := Not.intro
theorem negDouble (p : Prop) : p → Not (¬p) := _root_.not_not_intro
theorem negAbsurd (p q : Prop) : p → ¬p → q := absurd
theorem negElim (p q : Prop) : ¬p → p → q := Not.elim
theorem negNested (p q : Prop) (h : And p ¬q) : p ∧ (q → False) := h
theorem negHygiene (p Not False : Prop) (h : ¬ p) : p → _root_.False := h
theorem negShadow (p Not : Prop) (h : _root_.Not p) : ¬p := h
theorem negApply (p q : Prop) (x : p) (f : p → q) (n : Not q) : False :=
  Not.imp n f x
