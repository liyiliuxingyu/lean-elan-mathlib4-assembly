theorem usedName (p : Prop) : p -> p := fun h => h
theorem usedName (p q : Prop) : p -> q -> p := fun h k => h
