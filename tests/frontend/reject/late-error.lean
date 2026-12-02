theorem validFirst (p : Prop) : p -> p := fun h => h
theorem invalidSecond (p q : Prop) : p -> q := fun h => h
