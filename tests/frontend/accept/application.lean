theorem thread (p q r : Prop) (f : q -> r) (g : p -> q) : p -> r :=
  fun hp => f (g hp)

theorem distributeTerm (p q r : Prop) :
    (p -> q -> r) -> (p -> q) -> p -> r :=
  fun f g hp => f hp (g hp)

theorem giveFunction (p q r : Prop) (f : (p -> q) -> r) (hq : q) : r :=
  f (fun hp => hq)
