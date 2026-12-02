theorem groupedLambdaShadow (p : Prop) : p -> p -> p :=
  fun (p h : p) => h
