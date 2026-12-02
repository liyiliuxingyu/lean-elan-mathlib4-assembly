theorem wrongFunction (p q r : Prop) (f : (p -> q) -> r) : r :=
  f (fun hp => hp)
