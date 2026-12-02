theorem shadowClash (p q : Prop) : p -> q -> p :=
  fun h => fun h => h
