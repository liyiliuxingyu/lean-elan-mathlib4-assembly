theorem partialApply (p q r : Prop) (f : p -> q -> r) (hp : p) : r :=
  f hp
