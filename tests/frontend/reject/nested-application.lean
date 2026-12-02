theorem reversedComposition (p q r : Prop) (f : p -> q) (g : q -> r) :
    p -> r :=
  fun hp => f (g hp)
