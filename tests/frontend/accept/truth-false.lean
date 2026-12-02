theorem s14Truth : True := True.intro
theorem s14Contradiction (p : Prop) : False → p := False.elim
theorem s14ContradictionArrow (p q : Prop) (h : False) : p → q := False.elim h
theorem s14UnderBinder (p : Prop) : False → p := fun f => False.elim f
theorem s14AsArg (p q : Prop) (h : False) (f : p → q) : q := f (False.elim h)
theorem s14Reuse : False → True := s14Contradiction True
theorem s14ShadowTruth (True : Prop) (h : True) : True := h
theorem s14ShadowFalse (False : Prop) (h : False) : False := h
