theorem unclosedGroup (p q : Prop) (hp : p) (f : p -> q) : q :=
  f (hp
