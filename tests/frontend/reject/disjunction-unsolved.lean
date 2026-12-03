theorem badSumUnsolved (p : Prop) (h : p) : p :=
  Or.elim (Or.inl h) (fun hp => hp) (fun _ => h)
