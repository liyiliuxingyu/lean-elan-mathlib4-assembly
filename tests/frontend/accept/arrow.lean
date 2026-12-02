theorem keepFirst (p q : Prop) : p -> q -> p :=
  fun hp hq => hp

theorem keepSecond (p q : Prop) : p → q → q :=
  fun hp => fun hq => hq

theorem keepArrow (p q : Prop) : (p -> q) -> (p -> q) :=
  fun f => f
