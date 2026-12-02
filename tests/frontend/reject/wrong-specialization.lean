theorem applyPrior (p q : Prop) (f : p -> q) : p -> q := f

theorem wrongSpecialization (p q : Prop) (f : p -> q) (hq : q) : p :=
  applyPrior q p f hq
