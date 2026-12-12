theorem badTacticInference (p : Prop) (hp : p) : p := by
  have f := fun x => x
  exact f hp
