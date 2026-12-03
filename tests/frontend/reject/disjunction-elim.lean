theorem badSumElim (p q : Prop) (h : p ∧ q) : p :=
  Or.elim h (fun hp => hp) (fun hq => h.left)
