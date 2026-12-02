theorem wrongBinderOrder (p q : Prop) : p -> q -> p :=
  fun hp hq => hq
