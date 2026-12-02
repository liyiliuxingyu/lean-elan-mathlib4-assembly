theorem overApply (p q : Prop) (hp : p) (f : p -> q) : q :=
  f hp hp
