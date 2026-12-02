theorem wrongAnnotation (p q : Prop) (hp : p) : p -> p :=
  fun (h : q) => hp
