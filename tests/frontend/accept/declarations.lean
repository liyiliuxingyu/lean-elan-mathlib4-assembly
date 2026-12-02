theorem transfer (p q : Prop) (f : p -> q) : p -> q :=
  fun hp => f hp

theorem twiceTransfer (p q r : Prop) (f : p -> q) (g : q -> r) :
    p -> r :=
  fun hp => transfer q r g (transfer p q f hp)

theorem specializeArrow (p q : Prop) (f : p -> q) :
    (p -> q) -> (p -> q) :=
  transfer (p -> q) (p -> q) (fun h => h)

theorem localTransfer (p : Prop) (transfer : p) : p := transfer

theorem shadowPrelude (p : Prop) (cast : p) : p := cast
