theorem typedProof (p q : Prop) (f : p -> q) : p -> q :=
  fun (h : p) => f h

theorem typedFunction (p q : Prop) (hp : p) : (p -> q) -> q :=
  fun (f : p -> q) => f hp
